import unittest
from collect import forecast,shift,parse_rss,parse_un,parse_cer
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
        d=parse_rss(b'<rss xmlns:ht="https://trends.google.com/trending/rss"><channel><item><title>ESP32 launch</title><ht:approx_traffic>500+</ht:approx_traffic></item><item><title>football team</title></item></channel></rss>')
        self.assertEqual(d['total_feed_items'],2)
        self.assertEqual(d['matches'][0]['products'],['processors'])
    def test_un(self):
        d={'data':[{'cmdCode':'854231','period':'202610','reporterCode':36,'partnerCode':0,'flowCode':'M','primaryValue':1234}]}
        self.assertEqual(parse_un(json.dumps(d).encode(),'202610'),{'854231':1234})
        d['data'][0]['partnerCode']=156
        with self.assertRaises(ValueError):parse_un(json.dumps(d).encode(),'202610')
    def test_cer(self):
        h=b'This data is current as at 30 November 2026.<p>Table 8: Small generation unit - Solar batteries</p><table><tr><th>Year</th><th>ACT</th><th>NSW</th><th>NT</th><th>QLD</th><th>SA</th><th>TAS</th><th>VIC</th><th>WA</th><th>Total</th></tr><tr><td>2026</td><td>1</td><td>2</td><td>3</td><td>4</td><td>5</td><td>6</td><td>7</td><td>8</td><td>36</td></tr></table><p>Table 1: Number of small-scale systems installed by year</p><table><tr><th>Year</th><th>Hydro</th><th>PV</th><th>Wind</th><th>Water heaters</th><th>Batteries</th><th>Total</th></tr><tr><td>2026</td><td>0</td><td>7</td><td>0</td><td>0</td><td>36</td><td>43</td></tr></table>'
        d=parse_cer(h)
        self.assertEqual(d['battery_by_year']['2026']['total'],36)
        self.assertEqual(d['solar_pv_by_year']['2026'],7)
if __name__=='__main__':unittest.main()
