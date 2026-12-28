import csv, io, tempfile, unittest
from datetime import date
from pathlib import Path
from collector import HEADER,parse,source_url,write_private

def row(name="Example, Limited",code="22030010",direction="Import",month="10",year="2026"):
    return [name,"Street deliberately excluded","","","","","AB12 3CD",code,"Beverages",'Malt beer, "large" container',direction,month,year]
def payload(*rows,header=HEADER):
    s=io.StringIO(newline=""); w=csv.writer(s);w.writerow(header);w.writerows(rows);return s.getvalue().encode()
class CollectorTests(unittest.TestCase):
    def parse(self,*rows,term="beer"):return parse(payload(*rows),term,date(2026,12,28))
    def test_exact_quote_and_dedupe(self):
        rows,m=self.parse(row(),row())
        self.assertEqual(len(rows),1);self.assertEqual(m["duplicates"],1)
        self.assertEqual(rows[0]["company_name"],"Example, Limited")
        self.assertEqual(rows[0]["description"],'Malt beer, "large" container')
    def test_strip_addresses(self):
        rows,_=self.parse(row())
        self.assertEqual(rows[0]["area"],"AB12");self.assertNotIn("Street",str(rows))
    def test_direction(self):
        rows,_=self.parse(row(),row(direction="Export"))
        self.assertEqual({x["direction"] for x in rows},{"import","export"})
    def test_invalid_date(self):
        rows,m=self.parse(row(),row(month="13"),row(year="2030"))
        self.assertEqual(len(rows),1);self.assertEqual(m["rejected_rows"],2)
    def test_noncorporate_and_wrong_hs(self):
        rows,m=self.parse(row(),row(name="Jane Example"),row(code="12345678"))
        self.assertEqual(len(rows),1);self.assertEqual(m["rejected_rows"],2)
    def test_bicycle(self):
        rows,_=self.parse(row(code="87120030"),term="bicycles")
        self.assertEqual(rows[0]["commodity_code"],"87120030")
    def test_bad_header(self):
        with self.assertRaises(ValueError):parse(payload(row(),header=["wrong"]),"beer")
    def test_truncated_record(self):
        with self.assertRaises(ValueError):self.parse(row(),["truncated"])
    def test_empty(self):
        with self.assertRaises(ValueError):self.parse()
    def test_html(self):
        with self.assertRaises(ValueError):parse(b"<html>error</html>","beer")
    def test_unapproved_source(self):
        with self.assertRaises(ValueError):source_url("anything")
    def test_private_output_no_overwrite(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"out.json";write_private(p,{"a":1})
            self.assertEqual(p.stat().st_mode & 0o777,0o600)
            with self.assertRaises(FileExistsError):write_private(p,{"a":2})
if __name__=="__main__":unittest.main()
