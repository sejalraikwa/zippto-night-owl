import re, pandas as pd, matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
from reportlab.platypus import *
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
D='/usr/share/fonts/truetype/dejavu/'
pdfmetrics.registerFont(TTFont('S',D+'DejaVuSans.ttf')); pdfmetrics.registerFont(TTFont('SB',D+'DejaVuSans-Bold.ttf'))
pdfmetrics.registerFontFamily('S',normal='S',bold='SB',italic='S',boldItalic='SB')
ss=getSampleStyleSheet()
for s in ss.byName.values(): s.fontName='S'
for n in ['Title','Heading1','Heading2','Heading3']: ss[n].fontName='SB'
B=ss['BodyText']; B.fontSize=9; B.leading=12.5
C=B.clone('c',fontSize=7.5,leading=9)
Q=ss['Code']; Q.fontSize=6.3; Q.leading=7.6; Q.leftIndent=0
P=lambda t:Paragraph(t,B); H=lambda t:Paragraph(t,ss['Heading2'])
def T(rows,w=None):
    t=Table([[Paragraph(str(c),C) for c in r] for r in rows],colWidths=w,repeatRows=1)
    t.setStyle(TableStyle([('GRID',(0,0),(-1,-1),.3,colors.grey),('BACKGROUND',(0,0),(-1,0),colors.HexColor('#e8edf5')),('VALIGN',(0,0),(-1,-1),'TOP')])); return t
def doc(name,story): SimpleDocTemplate(name,pagesize=A4,leftMargin=40,rightMargin=40,topMargin=36,bottomMargin=36).build(story)

# ---- CFO memo ----
memo=([Paragraph('Night delivery: stop subsidising it, and shrink it',ss['Heading1']),
P('To: CFO · From: Analytics · Data: 28 Sep to 22 Nov 2026 (8 weeks)'),
H('Decision'),
P('<b>1.</b> End free night delivery now and charge ₹25 to everyone.<br/><b>2.</b> Close night delivery in Gurugram and Hyderabad (8 stores).<br/><b>3.</b> Keep Bengaluru and Mumbai for 8 more weeks, testing a ₹35 fee. Close them too if night margin after refunds is still negative.'),
H('Evidence'),
P('<b>1. Nights lose money.</b> Each night order loses ₹21.52 after store cost; each day order earns ₹97.17. The 8-week loss is ₹6.3 lakh, or ₹10.1 lakh once refunds are deducted. Night orders have lower AOV (₹475 vs ₹575), a ₹58 rider cost (day: about ₹35) and a higher refund rate (2.72% vs 1.81%).'),
P('<b>2. Free delivery buys orders that fade, at a high price.</b> It lifted night orders per user 14.9% (95% CI 10.3% to 19.4%), with no clear effect on how many users tried nights. The weekly lift fell from 37% to 0% by the last week. It cut night margin before store cost by 31% per user, about ₹129 per extra order.'),
P('<b>3. We see no habit that pays.</b> Day orders did not rise with free delivery (+1.0%, 95% CI about −0.8% to +2.7%). Total night orders slipped from 3,946 in launch week to 3,538 in week 8. 54% of early night users still ordered at night in the last two weeks, but each of those orders loses money as priced.'),
H('What it is worth (8 weeks, projected)'),
T([['Option','Before refunds','After refunds'],['As run (half free)','−₹6.3 lakh','−₹10.1 lakh'],['₹25 for all, 4 cities','−₹3.7 lakh','−₹7.2 lakh'],['₹25 for all, Bengaluru + Mumbai only','+₹0.6 lakh','−₹1.8 lakh']],[250,110,110]),
P('At ₹35, Bengaluru and Mumbai would about break even after refunds <i>only if no orders were lost</i>. Some will be, so treat ₹35 as a test, not a forecast. Cutting refunds or rider cost would also be needed for a real profit.'),
H('Risks'),
P('• Closing two cities may cost some customers their daytime orders too. The experiment changed only the fee, so it cannot measure this.<br/>• The saving assumes the ₹2,300 per store-night disappears when a store closes at night. Confirm leases and staff contracts.<br/>• Eight weeks is short, and includes a launch spike. Seasonality is untested.<br/>• Removing a perk may upset the free-delivery group. Watch their day orders weekly.')])

doc('cfo_memo.pdf',list(memo))

# ---- report ----
o=lambda n:pd.read_csv(f'outputs/{n}.csv')
sql=dict(re.findall(r'-- name: (\w+)\n(.*?;)',open('sql/02_questions.sql').read(),re.S))
ans=['316,981','Bengaluru ₹3,21,23,772; Mumbai ₹2,91,64,027; Gurugram ₹1,70,17,373; Hyderabad ₹1,68,15,853','16.89%','Night ₹475.08; day ₹575.30','Night 80.31%; day 66.58%','Night −₹21.52; day ₹97.17','Hyderabad (−₹52.14)','85.72% of 8,968 customers','Night 2.719%; day 1.810%','3,702','102,224','Free 0.7467; control 0.6501; lift +14.85%']
s=[Paragraph('Zippto Night Owl: analysis report',ss['Title']),
P('<b>Verdict:</b> night orders are margin-negative as run (−₹21.52 each). The CFO memo (M6) is on page 1.'),
H('M1. Data quality'),
T([['Issue','Rows affected','Fix','Rows after'],['Raw order rows','340,249','—','340,249'],
['Duplicate (order_id, status): 3,477 delivered, 123 refund, 102 cancelled','3,702 extra','Keep one; all pairs agree on IST time','336,547'],
['Test orders (C_TEST_QA, ₹1)','917 raw; 900 after dedupe','Drop','335,647'],
['City: 13 raw strings (case, aliases, trailing spaces)','102,359 non-canonical','Trim, lowercase, map to 4; matches store city','unchanged'],
['legacy_pos stamped UTC; app in IST','102,224 raw','Add 5:30 before any night/day split','unchanged'],
['Refunds as negative rows, stamped 6 h after the order','10,128 raw; 10,005 unique','Link by order_id minus “-R”; take the order’s time','—'],
['Cancelled orders','8,661 after cleaning','Exclude','316,981 delivered']],[190,100,160,65]),
H('M2. Unit economics since launch (₹ per order)')]
w=o('waterfall')
rows=[['','GMV','Discount','22% margin','Fee','Rider','Pack','Store','CM','CM after refunds']]
for _,r in w.iterrows(): rows.append(['Night' if r.night else 'Day']+[f'{r[c]:.2f}' for c in ['gmv','discount','margin','fee','rider','pack','store','cm','cm_after_refunds']])
s+=[T(rows),Spacer(1,6),P('By hour band and city:')]
b=o('by_band_city')
s+=[T([['City','Band','Orders','AOV','Net rev','Rider','Pack','Store','CM','After refunds']]+b.values.tolist()),
P('Before store cost, a night order earns about ₹49. Store cost adds ₹70, so nights are margin-negative overall and in every city and night band. Store cost is ₹20.6 lakh (16 stores × 56 nights × ₹2,300; no store-night was empty), allocated per night order within a city. The headline margin follows the cost sheet, which does not deduct refunds; the last column does.'),
H('M3. The 12 questions')]
qs=[l.split('. ',1)[1] for l in open('data/raw/questions.md') if re.match(r'\d+\. ',l)]
for i,(q,a) in enumerate(zip(qs,ans),1):
    s+=[KeepTogether([P(f'<b>{i}. {q.strip().replace('**','')}</b><br/>Answer: <b>{a}</b>'),XPreformatted(sql[f'q{i}'].replace('<','&lt;').replace(' FROM ','\nFROM ').replace(', round',',\n round'),Q)])]
e=o('experiment')
s+=[H('M4. Experiment: free night delivery vs control'),
P('<b>Randomisation:</b> 21,098 free vs 20,902 control (sample-ratio p = 0.34); city mix p = 0.49; pre-launch orders and GMV per user balanced. Signup age differs by 3 days (p = 0.009, about 0.03 standard deviations), too small to matter. Fees confirm delivery: night ₹0 free, ₹25 control.'),
T([['Metric','Control','Free','Difference','95% CI','Lift %','p']]+[[r.metric,f'{r.control:.3f}',f'{r.free:.3f}',f'{r["diff"]:.3f}',f'{r.ci_low:.3f} to {r.ci_high:.3f}',f'{r.lift_pct:.1f}','&lt;0.001' if r.p<0.001 else f'{r.p:.2g}'] for _,r in e.iterrows()],[150,55,55,55,100,40,50]),
P('Per-user metrics include users with no orders (Welch intervals). Per-order metrics are clustered by user. “Variable CM” excludes the fixed store cost, which does not differ by group. P-values are not adjusted for multiple tests.')]
n=o('novelty'); plt.figure(figsize=(7,2.6)); plt.errorbar(n.week,n.lift_pct,yerr=[n.lift_pct-n.lo,n.hi-n.lift_pct],fmt='o-',capsize=3); plt.axhline(0,color='grey',lw=.8)
plt.xlabel('Week (launch = 9)'); plt.ylabel('Lift in night orders/user, %'); plt.tight_layout(); plt.savefig('outputs/novelty.png',dpi=180)
s+=[Image('outputs/novelty.png',width=450,height=167),P('<b>Novelty:</b> the lift shrinks by about 4.0 points a week (standard error 0.67, p &lt; 0.001), reaching 0% in week 16. The 8-week average of 14.9% overstates the lasting effect. One flat week is not proof the effect is gone for good.'),
H('M5. Dashboard'),P('Live link: <b>https://amityf7zmxmg4efbzw6rsp.streamlit.app/</b>. Source: app.py. Filters: city, hour band, week, experiment group; drill-down city → store or hour band → hour → orders.'),
H('Bonus'),P('<b>Do night users order more by day?</b> No sign of it. Night users placed 0.432 day orders a week before launch and 0.430 after; others 0.425 and 0.430. Night users are self-selected, so the stronger test is the randomised one: day orders per user +1.0% (p = 0.28).'),
P('<b>Night demand forecast:</b> about 3,540 to 3,550 orders a week for the 4 weeks after 22 Nov (roughly flat, spread evenly over weekdays), <i>assuming the current fee split</i>. One-week-ahead backtest error over the last 4 weeks: 2.0%. It ignores holidays and any price change.'),
P('The “ask the data” chat was not built.'),
H('M7. AI judgment'),
P('<b>Where AI helped:</b> Claude profiled the data, wrote the SQL, statistics, dashboard, this report and the memo.'),
P('<b>How it was checked (also by Claude):</b> headline answers were recomputed separately in pandas and matched the SQL; all 3,702 duplicate pairs agreed on time after the UTC shift; cleaned cities were compared with each store’s city; row counts reconcile (316,981 + 10,005 + 8,661 = 335,647); the dashboard was run in Streamlit’s test harness.'),
P('<b>Where AI was wrong:</b> its first city mapping missed trailing spaces in “bengaluru ” and “hyderabad ”. The store-city check showed 19,267 mismatches; printing the raw strings exposed the cause, and the mapping now trims before matching.')]
doc('report.pdf',memo+[PageBreak()]+s)
