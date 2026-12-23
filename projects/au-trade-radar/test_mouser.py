import io,json,unittest
from urllib.parse import urlparse,parse_qs
from urllib.error import HTTPError
from mouser_lookup import request_for,lookup,LookupError,BASE

class TestMouser(unittest.TestCase):
    def test_request(self):
        r=request_for("partnumber"," STM32F103C8T6 ","fixture-not-a-real-key")
        self.assertEqual(urlparse(r.full_url).path,"/api/v1/search/partnumber")
        self.assertEqual(parse_qs(urlparse(r.full_url).query)["apiKey"],["fixture-not-a-real-key"])
        self.assertEqual(json.loads(r.data)["SearchByPartRequest"]["mouserPartNumber"],"STM32F103C8T6")
    def test_keyword(self):
        r=request_for("keyword","power mosfet","fixture")
        self.assertEqual(json.loads(r.data)["SearchByKeywordRequest"]["records"],10)
    def test_missing_or_invalid(self):
        for mode,term,key in [("keyword","chips",""),("order","chips","fixture"),("partnumber","a|b","fixture")]:
            with self.assertRaises(LookupError):request_for(mode,term,key)
    def test_mock_response(self):
        part={"ManufacturerPartNumber":"FIXTURE-NOT-REAL","Availability":"test only","PriceBreaks":[{"Quantity":1,"Price":"fixture","Currency":"AUD"}]}
        result=lookup("keyword","capacitor","fixture",lambda *a,**k:io.BytesIO(json.dumps({"Errors":[],"SearchResults":{"Parts":[part]}}).encode()))
        self.assertEqual(result["parts"],[part])
    def test_error_redaction(self):
        def reject(req,**kwargs):
            raise HTTPError(req.full_url,401,"invalid",{},None)
        with self.assertRaises(LookupError) as e:lookup("keyword","capacitor","fixture-sensitive",reject)
        self.assertNotIn("fixture-sensitive",str(e.exception))
    def test_invalid_response(self):
        with self.assertRaises(LookupError):lookup("keyword","capacitor","fixture",lambda *a,**k:io.BytesIO(b'{"Errors":[{"Message":"secret"}]}'))

if __name__=="__main__":unittest.main()
