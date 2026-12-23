import unittest
from collect import forecast,shift,parse_rss,parse_un
import json
class TestRadar(unittest.TestCase):
    def test_seasonal(self):
        p=[{'month':shift('2022-01',i),'value':100+i%12} for i in range(36)]
        f=forecast(p)
        self.assertEqual(f['model'],'Seasonal naive')
        self.assertEqual(f['points'][0]['month'],'2025-01')
        self.assertEqual(f['points'][0]['value'],100)
        self.assertEqual(f['wape_pct'],0)
    def test_gap(self):
        p=[{'month':shift('2022-01',i),'value':100} for i in range(36) if i!=20]
        self.assertIsNone(forecast(p))
    def test_rss(self):
        d=parse_rss(b'<rss xmlns:ht="https://trends.google.com/trending/rss"><channel><item><title>iPhone launch</title><ht:approx_traffic>500+</ht:approx_traffic></item><item><title>football team</title></item></channel></rss>')
        self.assertEqual(d['total_feed_items'],2)
        self.assertEqual(d['matches'][0]['products'],['phone'])
    def test_un(self):
        d={'data':[{'cmdCode':'847130','period':'202610','reporterCode':36,'partnerCode':0,'flowCode':'M','primaryValue':1234}]}
        self.assertEqual(parse_un(json.dumps(d).encode(),'202610'),{'847130':1234})
        d['data'][0]['partnerCode']=156
        with self.assertRaises(ValueError):parse_un(json.dumps(d).encode(),'202610')
if __name__=='__main__':unittest.main()
