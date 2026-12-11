"""
Simulated flight log for a FlyArystan-like low-cost carrier (summers 2025 and 2026).
Anchored on real public numbers (see README):
  * On-time performance (OTP): 73% in Jun-Aug 2025, 84% in Jun-Aug 2026 (Bizmedia, 10 Sep 2026)
  * Turnaround between flights: 30 minutes at FlyArystan (BES.media, 17 Dec 2024)
  * Average load factor: 81.7% (H1 2025) and 82.4% (H1 2026), Air Astana Group results
  All real numbers are listed in real_public_numbers.csv
  * OTP counts a flight as on time if it departs no more than 15 minutes late
Everything else (delay sizes, weather events, route times) is SIMULATED with a fixed random seed.
Run:  python generate_data.py   ->  data_raw.csv
"""
import numpy as np, pandas as pd, datetime as dt

SEED = 20261115
MIN_TURN = 25            # minutes a plane really needs on the ground (assumption)
ROUTES = {               # hub Almaty (ALA); approximate scheduled block time in minutes (assumption)
    'ALA-NQZ': 95, 'ALA-KGF': 80, 'ALA-CIT': 75, 'ALA-SCO': 165, 'ALA-GUW': 175}
TURN_CHOICES = [30, 40, 45, 60]
TURN_P = [0.55, 0.15, 0.15, 0.15]   # 30 min is the most common turnaround (real fact: FlyArystan uses 30)
N_AIRCRAFT = 8

def simulate(year, p_own, seed, lf_mean=82.0):
    rng = np.random.default_rng(seed)
    rows = []
    start = dt.date(year, 6, 1)
    for d in range(92):                       # 1 Jun - 31 Aug
        day = start + dt.timedelta(days=d)
        for ac in range(1, N_AIRCRAFT + 1):
            hub_routes = rng.choice(list(ROUTES), size=2, replace=True)
            legs = []
            for r in hub_routes:
                legs.append((r, 'out')); legs.append((r, 'back'))
            sched_dep = rng.integers(6*60, 8*60+30)           # first departure 06:00-08:30 (minutes after midnight)
            prev_arr_delay = 0.0
            for k, (route, direction) in enumerate(legs, start=1):
                block = ROUTES[route]
                turn = int(rng.choice(TURN_CHOICES, p=TURN_P)) if k > 1 else np.nan
                if k > 1:
                    sched_dep = prev_sched_arr + turn
                    inbound = prev_arr_delay
                    reactionary = max(0.0, inbound - (turn - MIN_TURN))   # delay not absorbed by the buffer
                else:
                    inbound = np.nan; reactionary = 0.0
                # own (new) delay: ground handling, weather, ATC, technical
                own = 0.0; cause = 'none'
                if rng.random() < p_own:
                    cause = rng.choice(['ground_handling','weather','atc','technical'], p=[0.40,0.30,0.20,0.10])
                    scale = {'ground_handling':14,'weather':45,'atc':22,'technical':70}[cause]
                    own = rng.exponential(scale)
                small = max(0.0, rng.normal(2, 3))            # normal small noise
                dep_delay = reactionary + own + small
                if reactionary >= max(own, 1.0) and dep_delay > 15: cause = 'reactionary'
                elif dep_delay <= 15: cause = 'none'
                arr_delay = max(-10.0, dep_delay + rng.normal(-3, 5))
                rows.append(dict(date=day, aircraft=f'AC{ac:02d}', rotation_no=k, route=route,
                                 direction=direction, sched_dep_min=int(sched_dep), sched_block_min=block,
                                 sched_turnaround_min=turn, inbound_arrival_delay_min=inbound,
                                 dep_delay_min=round(dep_delay,1), delay_cause=cause,
                                 load_factor_pct=int(np.clip(rng.normal(lf_mean,8),40,100))))
                prev_sched_arr = sched_dep + block
                prev_arr_delay = arr_delay
    df = pd.DataFrame(rows)
    return df

def make_raw(clean, rng):
    """Turn the simulated table into a messy 'as exported' file."""
    df = clean.copy()
    df['inbound_arrival_delay_min'] = df['inbound_arrival_delay_min'].round(1)
    df['flight_id'] = [f'FS{rng.integers(1000,9999)}' for _ in range(len(df))]
    h, m = df.sched_dep_min//60, df.sched_dep_min%60
    df['sched_dep_time'] = [f'{a:02d}:{b:02d}' for a, b in zip(h, m)]
    df = df.drop(columns=['sched_dep_min'])
    # mixed date formats
    fmt = rng.random(len(df)) < 0.25
    df['date'] = [d.strftime('%d.%m.%Y') if f else d.strftime('%Y-%m-%d') for d, f in zip(df['date'], fmt)]
    # route written in different ways
    df['route'] = [r if rng.random()>0.08 else r.lower().replace('-',' - ') for r in df['route']]
    # missing inbound delay for ~2% of connected flights (lost record)
    idx = df.index[(df.rotation_no>1)&(rng.random(len(df))<0.02)]
    df.loc[idx,'inbound_arrival_delay_min'] = np.nan
    # a few impossible values
    bad = rng.choice(df.index, size=30, replace=False)
    df.loc[bad[:15],'dep_delay_min'] = -999
    df.loc[bad[15:],'dep_delay_min'] = df.loc[bad[15:],'dep_delay_min'] + 1440   # typo: +24 h
    # exact duplicate rows (~1%)
    dups = df.sample(frac=0.01, random_state=1)
    df = pd.concat([df, dups]).sample(frac=1, random_state=2).reset_index(drop=True)
    cols = ['flight_id','date','aircraft','route','direction','rotation_no','sched_dep_time','sched_block_min',
            'sched_turnaround_min','inbound_arrival_delay_min','dep_delay_min','delay_cause','load_factor_pct']
    return df[cols]

if __name__ == '__main__':
    import sys
    P25, P26 = 0.265, 0.1715   # tuned so that simulated OTP is ~73% (2025) and ~84% (2026)
    d25 = simulate(2025, P25, SEED, lf_mean=81.7); d26 = simulate(2026, P26, SEED+1, lf_mean=82.4)   # load factor: real Air Astana Group averages, H1 2025 and H1 2026
    clean = pd.concat([d25, d26], ignore_index=True)
    clean['on_time'] = clean.dep_delay_min <= 15
    print('rows', len(clean), 'OTP 2025', round(clean[clean.date.map(lambda x:x.year)==2025].on_time.mean(),3),
          'OTP 2026', round(clean[clean.date.map(lambda x:x.year)==2026].on_time.mean(),3))
    raw = make_raw(clean.drop(columns=['on_time']), np.random.default_rng(SEED+2))
    raw.to_csv('data_raw.csv', index=False)
    print('raw rows', len(raw))
