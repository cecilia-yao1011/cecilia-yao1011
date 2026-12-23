import unittest
import pandas as pd
from analytics import ROOT,validate,compute
from analyze_retail import analyze

class TestAnalytics(unittest.TestCase):
    def test_baseline(self):
        o,a=validate(pd.read_csv(ROOT/'orders.csv'),'orders')
        s,b=validate(pd.read_csv(ROOT/'inventory.csv'),'inventory')
        out=compute(o,s)
        self.assertEqual(a['Accepted'],360)
        self.assertEqual(b['Accepted'],16)
        self.assertEqual(out['overall'].iloc[0].otif,45.0)
        self.assertEqual(out['exceptions'].orders.sum(),360)
        self.assertEqual((out['stock'].status=='Review').sum(),4)
    def test_dirty_data(self):
        raw=pd.read_csv(ROOT/'orders.csv').head(3)
        bad=raw.iloc[[0]].assign(order_id='bad', fulfilled_qty=-1)
        conflict=raw.iloc[[1]].assign(actual_days=99)
        _,audit=validate(pd.concat([raw,raw.iloc[[0]],bad,conflict]),'orders')
        self.assertEqual(audit['Exact duplicates'],1)
        self.assertEqual(audit['Quarantined'],3)
        self.assertEqual(audit['Accepted'],2)
    def test_retail(self):
        raw=pd.DataFrame({'InvoiceNo':['1','2','C3','4'],'StockCode':['A','B','A','C'],
            'InvoiceDate':['2011-01-01']*4,'Quantity':[10,2,-1,1],'UnitPrice':[2,1,2,0]})
        sales,months,products=analyze(raw)
        self.assertEqual(len(sales),2)
        self.assertEqual(months.gross_gbp.sum(),22)
        self.assertAlmostEqual(products.share_pct.sum(),100)
        self.assertEqual(products.iloc[0]['class'],'A')
if __name__=='__main__':
    unittest.main()
