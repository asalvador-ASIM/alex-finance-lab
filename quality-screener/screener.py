"""Quality-at-a-discount screener v1 (2026-12-08 framework, code 2026-12-19).
Gates: ROIC5y>15% (prefer >20), GM>30%, FCF conv>0.8, net debt/EBITDA<2.5, coverage>6x.
Discount: >=2 of earnings yield>8%, FCF yield>6%, P/E<15 or <0.7x median, >=30% below 52wk high.
Missing data = FAIL (never pass on unknown). Educational, paper only, not advice.
Input CSV columns: ticker,roic5y,gm,fcf_conv,nd_ebitda,coverage,ey,fcf_yield,pe,pe_median,pct_below_high
"""
import csv,sys
def num(v):
    try: return float(v)
    except: return None
def grade(r):
    g=lambda k:num(r.get(k))
    q=[g('roic5y') is not None and g('roic5y')>15, g('gm') is not None and g('gm')>30,
       g('fcf_conv') is not None and g('fcf_conv')>0.8, g('nd_ebitda') is not None and g('nd_ebitda')<2.5,
       g('coverage') is not None and g('coverage')>6]
    d=[g('ey') is not None and g('ey')>8, g('fcf_yield') is not None and g('fcf_yield')>6,
       (g('pe') is not None and g('pe')<15) or (g('pe') is not None and g('pe_median') and g('pe')<0.7*g('pe_median')),
       g('pct_below_high') is not None and g('pct_below_high')>=30]
    return all(q), sum(d)>=2, sum(q), sum(d)
if __name__=='__main__':
    if '--test' in sys.argv:
        assert grade(dict(roic5y=21,gm=70,fcf_conv=.9,nd_ebitda=1,coverage=10,ey=9,fcf_yield=7,pe=20,pe_median=30,pct_below_high=10))[:2]==(True,True)
        assert grade(dict(roic5y='',gm=70,fcf_conv=.9,nd_ebitda=1,coverage=10,ey=9,fcf_yield=7,pe=10,pe_median=30,pct_below_high=40))[0]==False
        assert grade(dict(roic5y=21,gm=70,fcf_conv=.9,nd_ebitda=1,coverage=10,ey=2,fcf_yield=2,pe=30,pe_median=30,pct_below_high=5))[1]==False
        print('All 3 self-tests passed.'); sys.exit(0)
    for r in csv.DictReader(open(sys.argv[1])):
        q,d,qs,ds=grade(r); print(r['ticker'], 'PASS' if q and d else 'fail', f'quality {qs}/5 discount {ds}/4')
