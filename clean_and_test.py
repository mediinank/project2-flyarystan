"""
Step 1: clean data_raw.csv -> data_clean.csv (every step is printed and explained)
Step 2: test the hypotheses (results saved in test_results.txt)
Run:  python clean_and_test.py
"""
import pandas as pd, numpy as np
from scipy import stats
log = []
def say(*a):
    t = ' '.join(str(x) for x in a); print(t); log.append(t)

raw = pd.read_csv('data_raw.csv')
say('=== CLEANING ===')
say('Raw rows:', len(raw))

# 1. exact duplicates
n = len(raw); df = raw.drop_duplicates().copy()
say(f'1. Removed exact duplicate rows: {n-len(df)}')

# 2. dates written in two formats (2025-08-28 and 28.08.2025) -> real dates
iso = df['date'].str.match(r'^\d{4}-\d{2}-\d{2}$')
df['date'] = np.where(iso, pd.to_datetime(df['date'], format='%Y-%m-%d', errors='coerce').astype('datetime64[ns]'),
                      pd.to_datetime(df['date'], format='%d.%m.%Y', errors='coerce').astype('datetime64[ns]'))
df['date'] = pd.to_datetime(df['date'])
say('2. Dates converted to one format. Unreadable dates:', int(df['date'].isna().sum()))
df['year'] = df['date'].dt.year
df['weekday'] = df['date'].dt.day_name()

# 3. route names written in different ways
df['route'] = df['route'].str.upper().str.replace(' ', '', regex=False)
say('3. Route names unified:', sorted(df['route'].unique()))

# 4. impossible delay values -> missing
bad_neg = (df['dep_delay_min'] == -999)
bad_big = (df['dep_delay_min'] >= 1440)      # 24 h or more: typo (+24 h), longest real delays in sources are about 12-15 h
df.loc[bad_neg | bad_big, 'dep_delay_min'] = np.nan
say(f'4. Impossible delays set to missing: {int(bad_neg.sum())} rows with -999 (missing code) and {int(bad_big.sum())} rows of 24 h or more')
say('   Longest delay kept (minutes):', df['dep_delay_min'].max())

# 5. rows without the target (departure delay) cannot be used
n = len(df); df = df[df['dep_delay_min'].notna()].copy()
say(f'5. Rows without departure delay removed: {n-len(df)}')

# 6. missing inbound delay: first flight of the day has no inbound flight (not applicable, kept empty);
#    other missing values are kept empty and only left out of the test that needs them
first = df['rotation_no'] == 1
miss = (~first) & df['inbound_arrival_delay_min'].isna()
say(f'6. First flights without inbound flight (empty on purpose): {int(first.sum())}; lost inbound records on later flights: {int(miss.sum())} (kept, not guessed)')

# 7. time of day
df['dep_hour'] = df['sched_dep_time'].str[:2].astype(int)
df['daypart'] = pd.cut(df['dep_hour'], bins=[0, 10, 17, 24], right=False, labels=['morning(<10)', 'midday(10-17)', 'evening(17+)'])

# 8. target columns
df['on_time'] = (df['dep_delay_min'] <= 15).astype(int)      # same 15-minute rule as the company's OTP
df['delayed_15'] = 1 - df['on_time']
df = df.sort_values(['date', 'aircraft', 'rotation_no']).reset_index(drop=True)
cols = ['flight_id','date','year','weekday','aircraft','route','direction','rotation_no','sched_dep_time','dep_hour','daypart',
        'sched_block_min','sched_turnaround_min','inbound_arrival_delay_min','dep_delay_min','delay_cause','load_factor_pct',
        'delayed_15','on_time']
df[cols].to_csv('data_clean.csv', index=False)
say('Clean rows:', len(df), ' columns:', len(cols))
say('Simulated OTP (departed <=15 min late): 2025 =', round(df[df.year==2025].on_time.mean()*100,1), '%, 2026 =', round(df[df.year==2026].on_time.mean()*100,1), '%  (real: 73% and 84%)')

# ---------------- hypotheses ----------------
say('\n=== HYPOTHESIS TESTS (significance level 0.05) ===')
def welch(a, b, name_a, name_b):
    t, p = stats.ttest_ind(a, b, equal_var=False)
    diff = a.mean() - b.mean()
    se = np.sqrt(a.var(ddof=1)/len(a) + b.var(ddof=1)/len(b))
    return diff, diff-1.96*se, diff+1.96*se, p
# Pair A: late inbound aircraft
A = df[(df.rotation_no > 1) & df.inbound_arrival_delay_min.notna()]
late = A[A.inbound_arrival_delay_min > 15].dep_delay_min; ok = A[A.inbound_arrival_delay_min <= 15].dep_delay_min
d, lo, hi, p = welch(late, ok, 'late', 'on time')
say('\nPAIR A  H0: average departure delay is the same when the incoming aircraft was late (>15 min) and when it was not.')
say('        H1: it is longer when the incoming aircraft was late.')
say(f'        flights: inbound late n={len(late)}, mean {late.mean():.1f} min | inbound not late n={len(ok)}, mean {ok.mean():.1f} min')
say(f'        difference = {d:.1f} min (95% CI {lo:.1f} to {hi:.1f}), Welch t-test p = {p:.2e}  ->  H0 {"REJECTED" if p<0.05 else "NOT rejected"}')
rA = (d, lo, hi, p, len(late), len(ok), late.mean(), ok.mean())
# Pair B: tight turnaround, only flights whose inbound was late
B = A[A.inbound_arrival_delay_min > 15]
tight = B[B.sched_turnaround_min == 30]; long_ = B[B.sched_turnaround_min > 30]
tab = np.array([[tight.delayed_15.sum(), len(tight)-tight.delayed_15.sum()], [long_.delayed_15.sum(), len(long_)-long_.delayed_15.sum()]])
chi, pB, _, _ = stats.chi2_contingency(tab, correction=False)
say('\nPAIR B  H0: among flights with a late incoming aircraft, the share of departures delayed >15 min is the same for a 30-min and a longer scheduled turnaround.')
say('        H1: the share is higher with the 30-min turnaround.')
say(f'        30 min: {tight.delayed_15.mean()*100:.1f}% delayed (n={len(tight)}) | longer: {long_.delayed_15.mean()*100:.1f}% delayed (n={len(long_)})')
say(f'        difference = {(tight.delayed_15.mean()-long_.delayed_15.mean())*100:.1f} percentage points, chi-square p = {pB:.2e}  ->  H0 {"REJECTED" if pB<0.05 else "NOT rejected"}')
rB = (tight.delayed_15.mean(), long_.delayed_15.mean(), len(tight), len(long_), pB)
# Pair C: morning vs evening
mo = df[df.daypart=='morning(<10)'].dep_delay_min; ev = df[df.daypart=='evening(17+)'].dep_delay_min
d, lo, hi, p = welch(ev, mo, 'evening', 'morning')
say('\nPAIR C  H0: average departure delay is the same for morning (before 10:00) and evening (17:00 or later) flights.')
say('        H1: evening flights are delayed more.')
say(f'        morning n={len(mo)}, mean {mo.mean():.1f} min | evening n={len(ev)}, mean {ev.mean():.1f} min')
say(f'        difference = {d:.1f} min (95% CI {lo:.1f} to {hi:.1f}), Welch t-test p = {p:.2e}  ->  H0 {"REJECTED" if p<0.05 else "NOT rejected"}')
rC = (d, lo, hi, p, len(mo), len(ev), mo.mean(), ev.mean())

say('\n=== EXTRA: what is behind delays of more than 15 minutes ===')
share = df[df.delayed_15==1].delay_cause.value_counts(normalize=True).mul(100).round(1)
say(share.to_string())
say('\nMean departure delay by rotation number (1 = first flight of the day):')
byrot = df.groupby('rotation_no').dep_delay_min.mean().round(1); say(byrot.to_string())
open('test_results.txt', 'w', encoding='utf-8').write('\n'.join(log))
