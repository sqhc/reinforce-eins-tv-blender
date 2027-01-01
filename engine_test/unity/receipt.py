"""Print only cache freshness on 198. Publish only validated Unity output."""
import hashlib
import json
from pathlib import Path
import re
import sys
import xml.etree.ElementTree as ET

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]


def date_only(path):
    try:
        xml = ET.parse(path)
    except FileNotFoundError:
        return "缓存文件不存在"
    except (OSError, ET.ParseError):
        return "无法读取或解析缓存"
    for element in xml.iter():
        fields = {k.split('}')[-1].lower():v for k,v in element.attrib.items()}
        value = fields.get('updatedate')
        if element.tag.split('}')[-1].lower() == 'updatedate':
            value = fields.get('value') or element.text
        if value and re.fullmatch(r'[0-9A-Za-z+.,:/ -]{4,64}',value.strip()):
            return value.strip()
    return "未找到可读的 UpdateDate"


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def publish(receipt, report):
    result = json.loads(receipt.read_text())
    if not (result['passed'] and result['importBlendShapeDeformPercent']
            and result['fbxSHA256']==sha(ROOT/'export/Reinforce_Eins_TV.fbx')
            and result['csvSHA256']==sha(ROOT/'reports/v7/lip_profile.csv')):
        raise ValueError('Unity receipt failed or inputs changed')
    samples = [s for s in result['samples'] if s['compensated']]
    if len(result['samples'])!=4 or result['openName'].split('.')[-1]!='open':
        raise ValueError('Missing control measurements or incorrect morph')
    if len(samples)!=2 or not re.fullmatch(r'[\w.\-]+', result['version']):
        raise ValueError('Unexpected Unity receipt')
    cells = []
    for row,(w,gap,visible) in zip(samples,[(.5,5.56,3.),(1.,9.16,6.75)]):
        if not (row['input']==w and row['percent']==100*w
                and abs(row['gap_mm']-gap)<.5 and abs(row['visible_mm']-visible)<.5):
            raise ValueError('Incorrect weight or error >= 0.5 mm')
        cells.append(f"{row['gap_mm']:.6f} / {row['visible_mm']:.2f}")
    line = f"| Unity {result['version']}，FBX | ✅ 编辑器实测 | "+' | '.join(cells)+' |'
    src=report.read_text()
    updated,count=re.subn(r'^\| Unity [^|]+，FBX \|.*$',line,src,flags=re.M)
    if count!=1:
        raise ValueError('Cannot identify the Unity compatibility row')
    report.write_text(updated)
    print(line)


if __name__=='__main__':
    if sys.argv[1]=='cache':
        path=Path.home()/'Library/Application Support/Unity/licenses/UnityEntitlementLicense.xml'
        print(f"Unity 198\n{path}\nUpdateDate = {date_only(path)}",file=sys.stderr)
    elif sys.argv[1]=='publish':
        publish(HERE/'results.json',ROOT/'reports/v7/engine_drive.md')
