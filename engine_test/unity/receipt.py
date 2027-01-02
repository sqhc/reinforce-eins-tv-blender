"""Gate Editor launch on the Hub cache date. Publish only validated Unity output."""
from datetime import date, datetime, timezone
import hashlib
import json
from pathlib import Path
import re
import sys
import xml.etree.ElementTree as ET

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]


CACHE = Path.home() / "Library/Unity/licenses/UnityEntitlementLicense.xml"


def current(value, now):
    # A date without a time includes the entire local calendar day.
    if re.fullmatch(r"\d{4}-\d{2}-\d{2}", value):
        return date.fromisoformat(value) >= now.astimezone().date()
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}[T ]\d{2}:\d{2}(:\d{2}(\.\d+)?)?(Z|[+-]\d{2}:?\d{2})?", value):
        raise ValueError("Unknown date format")
    stamp = datetime.fromisoformat(value.replace("Z", "+00:00"))
    return stamp.astimezone(timezone.utc) >= now


def cache_status(path, now):
    try:
        xml = ET.parse(path)
        values = []
        for element in xml.iter():
            fields = {k.split("}")[-1].lower(): v for k, v in element.attrib.items()}
            if element.tag.split("}")[-1].lower() == "updatedate":
                values.append((fields.get("value") or element.text or "").strip())
            elif "updatedate" in fields:
                values.append(fields["updatedate"].strip())
        if not values:
            return False, "未找到 UpdateDate"
        valid = [current(value, now) for value in values]
        return all(valid), ", ".join(dict.fromkeys(values))
    except FileNotFoundError:
        return False, "缓存文件不存在"
    except (OSError, ET.ParseError, ValueError, OverflowError, LookupError):
        return False, "无法读取 XML 或解析 UpdateDate"


def check_cache(diagnostic=False):
    now = datetime.now(timezone.utc)
    valid, value = cache_status(CACHE, now)
    if diagnostic:
        print(f"Unity 198\n{CACHE}", file=sys.stderr)
    elif not valid:
        print("未检测到有效缓存。请在 Unity Hub 中登录 Personal 账号，"
              f"等待 Hub 刷新后重试。缓存路径：{CACHE}", file=sys.stderr)
    print(f"UpdateDate = {value}  UTC now = {now.isoformat()}", file=sys.stderr)
    return valid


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
    if sys.argv[1]=='preflight':
        sys.exit(0 if check_cache() else 2)
    elif sys.argv[1]=='cache':
        check_cache(diagnostic=True)
    elif sys.argv[1]=='publish':
        publish(HERE/'results.json',ROOT/'reports/v7/engine_drive.md')
