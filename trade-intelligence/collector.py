"""Deterministic, free official HMRC collector. No LLMs, paid APIs or secrets."""
from __future__ import annotations
import argparse, csv, io, json, os, re, sys, tempfile
from datetime import date
from pathlib import Path
from urllib.parse import urlencode, urlsplit
from urllib.request import Request, urlopen

HEADER = ["CompanyName","Address1","Address2","Address3","Address4","Address5","PostCode","CommodityCode","HS2Description","CN8Description","TradeTypeDescription","Month","Year"]
SOURCES = {"beer": r"^(220300|220291)", "bicycles": r"^(871160|871200|87149[0-9]|401150|401320|851210)"}
CORPORATE = re.compile(r"\b(?:LTD|LIMITED|PLC|LLP|INC|CORP|GMBH|BV|SAS|AG|LLC|CO LTD|CO LIMITED|PTE LTD|SA|SARL)\.?$", re.I)
MAX_BYTES = 12 * 1024 * 1024
BASE = "https://www.uktradeinfo.com/umbraco/api/searchdownload/traders"

def source_url(term: str) -> str:
    if term not in SOURCES:
        raise ValueError("unapproved source term")
    return BASE + "?" + urlencode({"q":"","commodities":term,"filename":"Trader search results.csv"})

def parse(raw: bytes, term: str, today: date | None = None) -> tuple[list[dict],dict]:
    today = today or date.today()
    if term not in SOURCES or not raw or len(raw)>MAX_BYTES:
        raise ValueError("invalid input or size")
    try:
        data = raw.decode("utf-8-sig", errors="strict")
    except UnicodeDecodeError as exc:
        raise ValueError("unsupported source encoding") from exc
    rows = csv.reader(io.StringIO(data, newline=""), strict=True)
    if next(rows, []) != HEADER:
        raise ValueError("source header drift: no records accepted")
    observed = {}
    raw_rows = rejected = duplicates = 0
    for row in rows:
        raw_rows += 1
        if len(row) != len(HEADER):
            raise ValueError("malformed CSV row: reject entire export")
        company = " ".join(row[0].split())
        code, direction = row[7].strip(), row[10].strip().lower()
        if not (len(company)<=350 and CORPORATE.search(company) and re.fullmatch(r"[0-9]{8}",code)
                and re.match(SOURCES[term],code) and direction in ("import","export")):
            rejected += 1; continue
        try:
            period = date(int(row[12]), int(row[11]), 1)
        except (ValueError, OverflowError):
            rejected += 1; continue
        if period > today.replace(day=1) or period.year < 2000:
            rejected += 1; continue
        postcode = row[6].strip().upper().split()
        area = postcode[0] if len(postcode)==2 and re.fullmatch(r"[A-Z]{1,2}\d[A-Z\d]?",postcode[0]) else ""
        key = (company.upper(),area,code,direction,period.isoformat())
        if key in observed:
            duplicates += 1; continue
        observed[key] = dict(source_id="uk_hmrc",market="GB",company_name=company,area=area,
                             commodity_code=code,description=row[9].strip(),direction=direction,
                             period_start=period.isoformat(),granularity="trader_month")
    if not observed:
        raise ValueError("no valid records: do not treat as success")
    return list(observed.values()), dict(source_id="uk_hmrc", search_term=term, request_url=source_url(term),
        raw_rows=raw_rows, accepted_rows=len(observed), rejected_rows=rejected, duplicates=duplicates)

def download(term: str) -> bytes:
    req = Request(source_url(term),headers={"User-Agent":"CaiusData-PublicTradeResearch/1.0","Accept":"text/csv"})
    with urlopen(req, timeout=45) as reply:
        dest = urlsplit(reply.geturl())
        if dest.scheme!="https" or dest.hostname!="www.uktradeinfo.com":
            raise ValueError("unexpected redirect host")
        if reply.status != 200 or reply.headers.get_content_type() not in ("text/csv","application/csv","application/octet-stream"):
            raise ValueError("unexpected HTTP response")
        raw = reply.read(MAX_BYTES+1)
        if len(raw)>MAX_BYTES: raise ValueError("source above configured size bound")
        return raw

def write_private(path: Path, obj: dict) -> None:
    if path.exists(): raise FileExistsError("refusing overwrite")
    path.parent.mkdir(parents=True,exist_ok=True)
    fd,tmp = tempfile.mkstemp(prefix=".trade-",dir=path.parent)
    try:
        with os.fdopen(fd,"w",encoding="utf-8") as f:
            json.dump(obj,f,ensure_ascii=False)
        os.link(tmp,path)
    finally:
        os.unlink(tmp)

def main() -> int:
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--term",choices=SOURCES,required=True)
    p.add_argument("--file",type=Path,help="Explicit local source fixture, instead of an HTTP download")
    p.add_argument("--output",type=Path,required=True)
    args=p.parse_args()
    raw=args.file.read_bytes() if args.file else download(args.term)
    rows,run=parse(raw,args.term)
    # Private output never contains street addresses, emails, phone numbers or credentials.
    write_private(args.output,{"run":run,"observations":rows})
    print(json.dumps(run))
    return 0
if __name__=="__main__":
    try: sys.exit(main())
    except (ValueError,OSError,csv.Error) as exc:
        print(f"Collection failed: {exc}",file=sys.stderr);sys.exit(1)
