# FlyArystan: why flights are late

## Problem
In summer 2025 only 73% of FlyArystan flights left on time (84% in summer 2026). Late flights also cost money: in 2024 the regulator fined the airline 3.69 million tenge.

## Bottleneck
The short time between flights. The airline plans only 30 minutes on the ground, so when one plane is late, the next flights are late too.

## How a turnaround works
Plane lands -> passengers leave -> cleaning and refuelling -> new passengers board -> departure.
All of this must fit in 30 minutes. A plane that lands late uses up the time before the work even starts, so the delay passes to the next flight.

## Possible reasons for delays (most likely first)
1. A late incoming plane (the delay comes from the previous flight). I test this one.
2. Ground handling (cleaning, fuel, baggage).
3. Weather.
4. Air traffic control or technical problems.

## Data
- Real: real_public_numbers.csv, 15 public facts with links and download date.
- Simulated: data_raw.csv and data_clean.csv, a flight log I generated with generate_data.py from those real numbers. I did this because no flight-by-flight delay data is public.

## My three tests (each has H0 and H1)
A. Is the next departure later when the incoming plane was late? Yes: 37.8 minutes later.
B. After a late plane, are more flights late with a 30-minute turnaround than with a longer one? Yes: 94% vs 61%.
C. Are evening flights later than morning flights? Yes: 8.8 minutes later.
H0 was rejected in all three tests. The data are simulated, so I trust the direction, not the exact numbers.

## How I cleaned the data
1. Removed 59 duplicate rows.
2. Made all dates one format and wrote route names the same way.
3. Removed 30 rows with impossible delays (-999 or 24 hours or more).
4. Left missing "incoming delay" values empty (only test A does not use them).
5. Added columns: time of day, delayed more than 15 minutes, on time.
The same steps are in clean_and_test.py.

## Files
data_raw.csv, data_clean.csv, data_dictionary.csv, real_public_numbers.csv, generate_data.py, clean_and_test.py, test_results.txt, data_note.pdf, memo.pdf

## Sources (downloaded 15 Nov 2026)
- Bizmedia.kz, 10 Sep 2026 (on-time performance)
- BES.media, 17 Dec 2024 (causes of delays, 30-minute turnaround)
- Bizmedia.kz, 24 Jul 2024 (fine)
- Lada.kz, July 2026 (11-hour delays in Aktau)
- BES.media, H1 2026 company results (passengers, load factor, fleet)
Full links are in real_public_numbers.csv.
