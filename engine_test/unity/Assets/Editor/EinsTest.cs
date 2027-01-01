// Editor-only FBX acceptance test. No saved scene, no edits to the source FBX.
using System;
using System.IO;
using System.Linq;
using System.Globalization;
using System.Collections.Generic;
using UnityEditor;
using UnityEngine;
using UO = UnityEngine.Object;

public static class EinsTest {
    const string Asset = "Assets/Source.fbx";
    [Serializable] class Row {
        public float input, percent, gap_mm, visible_mm, gap_error_mm, visible_error_mm;
        public int interior_rays;
        public bool compensated;
    }
    [Serializable] class Receipt {
        public string version = Application.unityVersion;
        public string fbxSHA256, csvSHA256, openName;
        public int mapped;
        public bool importBlendShapeDeformPercent;
        public List<Row> samples = new List<Row>();
        public bool passed = true;
    }
    static string Hash(string path) {
        using (var hash = System.Security.Cryptography.SHA256.Create())
            return BitConverter.ToString(hash.ComputeHash(File.ReadAllBytes(path))).Replace("-","").ToLowerInvariant();
    }
    static void Require(bool ok, string msg) {
        if (!ok) throw new InvalidOperationException(msg);
    }
    // Positions in the profile are in metres, with +Y up and +Z towards the camera.
    // Determine FBX axis signs and scene units by matching ALL entries, including asymmetry.
    static Matrix4x4 Calibration(Vector3[] rest, Vector4[] rows, out float[] dz) {
        foreach(float scale in new[]{1f,.01f,100f})
        foreach(int x in new[]{-1,1})
        foreach(int y in new[]{1,-1})
        foreach(int z in new[]{1,-1})
        foreach(bool swap in new[]{false,true}) {
            var a = Matrix4x4.Scale(new Vector3(x,y,z)*scale);
            if (swap) { var col = a.GetColumn(1); a.SetColumn(1,a.GetColumn(2)); a.SetColumn(2,col); }
            var pts = rest.Select(a.MultiplyPoint3x4).ToArray();
            var offsets = new float[rest.Length];
            bool valid = true;
            foreach(var row in rows) {
                bool found = false;
                for (int i=0;i<pts.Length;i++) {
                    if ((pts[i]-(Vector3)row).sqrMagnitude > 1e-10f) continue;
                    offsets[i] = row.w;
                    found = true;
                }
                if (!found) { valid=false; break; }
            }
            if (valid) { dz=offsets; return a; }
        }
        throw new Exception("Could not match all 266 profile positions. Check FBX units and compression.");
    }

    // Orthographic first hits on the actual BakeMesh output. Keep the largest Z.
    static Vector3[] Trace(SkinnedMeshRenderer r, bool head, Matrix4x4 toProfile,
                           double[] depth, bool[] inner) {
        var mesh = new Mesh();
        try {
            r.BakeMesh(mesh,false);
            var mat = toProfile * r.transform.localToWorldMatrix;
            Vector3[] v = mesh.vertices.Select(mat.MultiplyPoint3x4).ToArray();
            int interiors=0;
            for (int s=0;s<mesh.subMeshCount;s++) {
                string name=r.sharedMaterials[s].name;
                bool wall=head && (name.Contains("M_Mouth") || name.Contains("M_Lash"));
                if (wall) interiors++;
                int[] idx=mesh.GetTriangles(s);
                for (int i=0;i<idx.Length;i+=3) {
                    Vector3 p=v[idx[i]], q=v[idx[i+1]], t=v[idx[i+2]], u=q-p, b=t-p;
                    double det=(double)u.x*b.y-(double)u.y*b.x;
                    if (Math.Abs(det)<1e-14) continue;
                    for(int j=-38;j<=24;j++) {
                        double h=1.4965+j*.00025;
                        if (h<Math.Min(p.y,Math.Min(q.y,t.y)) || h>Math.Max(p.y,Math.Max(q.y,t.y))) continue;
                        double dy=h-p.y;
                        for(int k=-80;k<=80;k++) {
                            double dx=k*.00025-p.x, a=(dx*b.y-dy*b.x)/det, c=(dy*u.x-dx*u.y)/det;
                            if (Math.Min(a,Math.Min(c,1-a-c)) < -1e-6) continue;
                            int at=(j+38)*161+k+80;
                            double z=p.z+a*u.z+c*b.z;
                            if(z>depth[at]) { depth[at]=z; inner[at]=wall; }
                        }
                    }
                }
            }
            Require(!head || interiors==2,"Missing M_Mouth or M_Lash material slot");
            return v;
        } finally { UO.DestroyImmediate(mesh); }
    }

    static void Measure(GameObject model, Vector4[] profile, Receipt result) {
        var renderers=model.GetComponentsInChildren<SkinnedMeshRenderer>(true);
        var head=renderers.Single(r=>r.name=="GEO-Head");
        var mouth=renderers.Single(r=>r.name=="GEO-Mouth");
        var jaw=model.GetComponentsInChildren<Transform>(true).Single(t=>t.name=="jaw");
        Quaternion before=jaw.localRotation;
        var m=mouth.sharedMesh;
        int key=Enumerable.Range(0,m.blendShapeCount).Single(i=>
            m.GetBlendShapeName(i).Split('.').Last()=="open");
        result.openName=m.GetBlendShapeName(key);
        Require(Mathf.Abs(m.GetBlendShapeFrameWeight(key,m.GetBlendShapeFrameCount(key)-1)-100)<.001f,
                "Expected FBX full frame weight 100");
        Mesh source=head.sharedMesh, runtime=UO.Instantiate(source);
        try {
            head.sharedMesh=runtime;
            var basis=source.vertices;
            var world=basis.Select(head.transform.TransformPoint).ToArray();
            Matrix4x4 map=Calibration(world,profile,out float[] dz);
            result.mapped=dz.Count(x=>x!=0);
            var bind=world.Select(map.MultiplyPoint3x4).ToArray();
            int upper=Array.FindIndex(bind,p=>Vector3.Distance(p,new Vector3(0,1.49748f,.0665f))<.00001f);
            int lower=Array.FindIndex(bind,p=>Vector3.Distance(p,new Vector3(0,1.49552f,.0665f))<.00001f);
            Require(upper>=0 && lower>=0,"Missing central rim");
            Vector3 up=head.transform.worldToLocalMatrix.MultiplyVector(map.inverse.MultiplyVector(Vector3.up));
            foreach(float weight in new[]{.5f,1f})
            foreach(bool compensate in new[]{false,true}) {
                float pct=Mathf.Clamp(weight * 100f, 0f, 100f);
                mouth.SetBlendShapeWeight(key,pct);
                float read=mouth.GetBlendShapeWeight(key);
                Require(Math.Abs(read-pct)<.001 && Quaternion.Angle(before,jaw.localRotation)<.01,"Unexpected pose");
                var vertices=new Vector3[basis.Length];
                for (int i=0;i<vertices.Length;i++)
                    vertices[i]=basis[i]+up*(compensate ? dz[i]*read*.01f : 0f);
                runtime.vertices=vertices;
                var depth=Enumerable.Repeat(double.NegativeInfinity,161*63).ToArray();
                var inside=new bool[depth.Length];
                var h=Trace(head,true,map,depth,inside);
                Trace(mouth,false,map,depth,inside);
                var row=new Row { input=weight, percent=read, compensated=compensate,
                    gap_mm=1000*(h[upper].y-h[lower].y), interior_rays=inside.Count(hit=>hit),
                    visible_mm=.25f*Enumerable.Range(0,63).Count(j=>inside[j*161+80]) };
                row.gap_error_mm=row.gap_mm-(weight==1?9.16f:5.56f);
                row.visible_error_mm=row.visible_mm-(weight==1?6.75f:3f);
                if(compensate) result.passed &= Mathf.Abs(row.gap_error_mm)<.5f && Mathf.Abs(row.visible_error_mm)<.5f;
                result.samples.Add(row);
            }
        } finally { head.sharedMesh=source; UO.DestroyImmediate(runtime); }
    }

    [MenuItem("Eins/Run mouth regression")]
    public static void Run() {
        string project=Path.GetDirectoryName(Application.dataPath);
        string root=Path.GetFullPath(Path.Combine(project,"../.."));
        string csv=Path.Combine(root,"reports/v7/lip_profile.csv");
        string fbx=Path.Combine(root,"export/Reinforce_Eins_TV.fbx");
        string output=Path.Combine(project,"results.json");
        if (File.Exists(output)) File.Delete(output);
        var profile=File.ReadLines(csv).Skip(1).Where(l=>l.Trim().Length!=0).Select(line=>{
            var f=line.Split(',').Select(x=>float.Parse(x,CultureInfo.InvariantCulture)).ToArray();
            return new Vector4(f[0],f[1],f[2],f[3]);
        }).ToArray();
        Require(profile.Length==266,"Wrong lip table");
        File.Copy(fbx,Path.Combine(project,Asset),true);
        AssetDatabase.ImportAsset(Asset,ImportAssetOptions.ForceSynchronousImport|ImportAssetOptions.ForceUpdate);
        var importer=(ModelImporter)AssetImporter.GetAtPath(Asset);
        importer.isReadable=true;
        importer.importBlendShapes=true;
        importer.importBlendShapeDeformPercent=true;
        importer.meshCompression=ModelImporterMeshCompression.Off;
        importer.materialImportMode=ModelImporterMaterialImportMode.ImportStandard;
        importer.importAnimation=false;
        importer.SaveAndReimport();
        importer=(ModelImporter)AssetImporter.GetAtPath(Asset);
        Require(importer.importBlendShapes && importer.importBlendShapeDeformPercent,
                "FBX import must preserve blend shapes and deform percent");
        var model=UO.Instantiate(AssetDatabase.LoadAssetAtPath<GameObject>(Asset));
        try {
            var result=new Receipt {fbxSHA256=Hash(fbx),csvSHA256=Hash(csv),
                importBlendShapeDeformPercent=importer.importBlendShapeDeformPercent};
            Measure(model,profile,result);
            var json=JsonUtility.ToJson(result,true);
            File.WriteAllText(output,json+"\n");
            Debug.Log(json);
            Require(result.passed,"Deviation >= 0.5 mm");
        } finally { UO.DestroyImmediate(model); }
    }
}
