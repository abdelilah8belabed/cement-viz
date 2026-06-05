import json, base64, io, csv, math, re
from collections import defaultdict

# Load raw CSV
with open(r'C:\Users\HP\.claude\projects\C--Users-HP\51ae95e8-0bd9-48ef-8fe3-9eaae7b96558\tool-results\mcp-claude_ai_Google_Drive-download_file_content-1780593511364.txt', 'r', encoding='utf-8') as f:
    raw = f.read()
data = json.loads(raw)
csv_bytes = base64.b64decode(data['content'])
csv_text = csv_bytes.decode('utf-8')

def pn(s):
    s = str(s).strip()
    if not s or s in ('_', '-', ''): return None
    try: return float(s.replace(',', '.'))
    except: return None

# Parse samples
reader = csv.reader(io.StringIO(csv_text))
next(reader)
samples = []
for row in reader:
    if not row or not row[0].strip(): continue
    x = pn(row[1]) if len(row) > 1 else None
    y = pn(row[2]) if len(row) > 2 else None
    if x is None or y is None: continue
    sid = row[0].strip()
    s = {
        'id': sid, 'x': x, 'y': y,
        'z1': pn(row[3]) if len(row)>3 else None,
        'z2': pn(row[4]) if len(row)>4 else None,
        'SiO2':  pn(row[5])  if len(row)>5  else None,
        'Al2O3': pn(row[6])  if len(row)>6  else None,
        'Fe2O3': pn(row[7])  if len(row)>7  else None,
        'MgO':   pn(row[8])  if len(row)>8  else None,
        'MnO':   pn(row[9])  if len(row)>9  else None,
        'CaO':   pn(row[10]) if len(row)>10 else None,
        'Na2O':  pn(row[11]) if len(row)>11 else None,
        'K2O':   pn(row[12]) if len(row)>12 else None,
        'TiO2':  pn(row[13]) if len(row)>13 else None,
        'P2O5':  pn(row[14]) if len(row)>14 else None,
    }
    # Fix Q49-2: swap MgO <-> CaO
    if sid == 'Q49-2':
        s['MgO'], s['CaO'] = s['CaO'], s['MgO']
    s['incomplete'] = s['P2O5'] is None
    samples.append(s)

print(f"Total samples: {len(samples)}, Incomplete: {sum(1 for s in samples if s['incomplete'])}")

# Lambert Maroc Nord -> WGS84
def lcc_to_wgs84(easting, northing):
    a = 6378249.145; f_inv = 293.465; f = 1/f_inv
    e2 = 2*f - f**2; e = math.sqrt(e2)
    lat0 = math.radians(33.3); lon0 = math.radians(-5.4)
    n = math.sin(lat0); FE = 500000; FN = 300000; k0 = 0.999625769
    def m(lat): return math.cos(lat)/math.sqrt(1-e2*math.sin(lat)**2)
    def t(lat):
        sl = math.sin(lat)
        return math.tan(math.pi/4 - lat/2)*((1+e*sl)/(1-e*sl))**(e/2)
    m0 = m(lat0); t0 = t(lat0)
    F = m0/(n*t0**n); rho0 = a*k0*F*t0**n
    x = easting - FE; y = northing - FN
    rho = math.copysign(math.sqrt(x**2+(rho0-y)**2), n)
    theta = math.atan2(x, rho0-y)
    tv = (rho/(a*k0*F))**(1/n)
    lat = math.pi/2 - 2*math.atan(tv)
    for _ in range(10):
        sl = math.sin(lat)
        lat = math.pi/2 - 2*math.atan(tv*((1-e*sl)/(1+e*sl))**(e/2))
    return math.degrees(lat), math.degrees(lon0 + theta/n)

# Compute per-sample ratios
def calc_ratios(s):
    si, al, fe, cao = s['SiO2'], s['Al2O3'], s['Fe2O3'], s['CaO']
    if None in (si, al, fe, cao): return None, None, None
    d = 2.8*si + 1.18*al + 0.65*fe
    if d == 0: return None, None, None
    lsf = 100*cao/d
    sr = si/(al+fe) if (al+fe) > 0 else None
    ar = al/fe if fe > 0 else None
    return lsf, sr, ar

for s in samples:
    s['lsf'], s['sr'], s['ar'] = calc_ratios(s)

def is_eligible(s):
    if s['incomplete']: return False
    lsf, sr, ar = s['lsf'], s['sr'], s['ar']
    mgo, p2o5 = s['MgO'], s['P2O5']
    if None in (lsf, sr, ar, mgo, p2o5): return False
    return (92 <= lsf <= 98) and (2 <= sr <= 3) and (1.5 <= ar <= 2.5) and (mgo <= 5) and (p2o5 <= 0.5)

for s in samples:
    s['eligible'] = is_eligible(s)

print(f"Eligible: {sum(1 for s in samples if s['eligible'])}")

# Group by borehole
groups = defaultdict(list)
for s in samples:
    groups[(s['x'], s['y'])].append(s)

def borehole_name(sid):
    m = re.match(r'^(.*?)(?:-N?\d+)$', sid)
    return m.group(1) if m else sid

def safe_mean(vals):
    v = [x for x in vals if x is not None and math.isfinite(x)]
    return round(sum(v)/len(v), 3) if v else None

def lsf_label(v):
    if v is None: return 'N/A'
    if v < 90:   return 'LOW'
    if v < 92:   return 'BORDERLINE'
    if v <= 98:  return 'OPTIMAL'
    if v <= 105: return 'LIME-RICH'
    return 'EXCESS LIME'

def lsf_color(v):
    if v is None: return '#888888'
    if v < 90:   return '#D04A3C'
    if v < 92:   return '#E89B3C'
    if v <= 98:  return '#4A9A4A'
    if v <= 105: return '#3B82C4'
    return '#6B4FB8'

features = []
lsf_all, sr_all, ar_all = [], [], []
oxides = ['SiO2','Al2O3','Fe2O3','MgO','MnO','CaO','Na2O','K2O','TiO2','P2O5']

for i, ((bx, by), slist) in enumerate(sorted(groups.items())):
    lat, lng = lcc_to_wgs84(bx, by)
    name = borehole_name(slist[0]['id'])

    lsf_v = [s['lsf'] for s in slist if s['lsf'] is not None]
    sr_v  = [s['sr']  for s in slist if s['sr']  is not None and math.isfinite(s['sr'])]
    ar_v  = [s['ar']  for s in slist if s['ar']  is not None and math.isfinite(s['ar'])]
    lsf_all.extend(lsf_v)
    sr_all.extend(sr_v)
    ar_all.extend(ar_v)

    z1s = [s['z1'] for s in slist if s['z1'] is not None]
    z2s = [s['z2'] for s in slist if s['z2'] is not None]
    means = {ox: safe_mean([s[ox] for s in slist]) for ox in oxides}
    incomplete_c = sum(1 for s in slist if s['incomplete'])
    eligible_c   = sum(1 for s in slist if s['eligible'])
    mean_lsf = safe_mean(lsf_v)

    feat = {
        'type': 'Feature',
        'id': i,
        'geometry': {'type': 'Point', 'coordinates': [round(lng,6), round(lat,6)]},
        'properties': {
            'bhId': name,
            'lamX': int(bx), 'lamY': int(by),
            'count': len(slist),
            'incomplete': bool(incomplete_c > 0),
            'incompleteCount': incomplete_c,
            'eligibleCount': eligible_c,
            'z1max': max(z1s) if z1s else None,
            'z2min': min(z2s) if z2s else None,
            'meanLSF': round(mean_lsf, 1) if mean_lsf is not None else None,
            'meanSR':  round(safe_mean(sr_v), 2) if safe_mean(sr_v) is not None else None,
            'meanAR':  round(safe_mean(ar_v), 2) if safe_mean(ar_v) is not None else None,
            'lsfColor': lsf_color(mean_lsf),
            'lsfLabel': lsf_label(mean_lsf),
            'meanSiO2':  means['SiO2'],  'meanAl2O3': means['Al2O3'],
            'meanFe2O3': means['Fe2O3'], 'meanMgO':   means['MgO'],
            'meanMnO':   means['MnO'],   'meanCaO':   means['CaO'],
            'meanNa2O':  means['Na2O'],  'meanK2O':   means['K2O'],
            'meanTiO2':  means['TiO2'],  'meanP2O5':  means['P2O5'],
        }
    }
    features.append(feat)

geojson = {'type': 'FeatureCollection', 'features': features}

all_lats = [f['geometry']['coordinates'][1] for f in features]
all_lngs = [f['geometry']['coordinates'][0] for f in features]
centroid = {'lat': round(sum(all_lats)/len(all_lats),6), 'lng': round(sum(all_lngs)/len(all_lngs),6)}
print(f"Centroid: {centroid}")

valid_lsf = [v for v in lsf_all if v is not None and math.isfinite(v)]
valid_sr  = [v for v in sr_all  if v is not None and math.isfinite(v) and v < 100]
valid_ar  = [v for v in ar_all  if v is not None and math.isfinite(v) and v < 50]

total_eligible   = sum(1 for s in samples if s['eligible'])
total_incomplete = sum(1 for s in samples if s['incomplete'])
rej_mgo  = sum(1 for s in samples if s['MgO']  is not None and s['MgO']  > 5)
rej_p2o5 = sum(1 for s in samples if s['P2O5'] is not None and s['P2O5'] > 0.5)
gm = {}
for ox in oxides:
    vals = [s[ox] for s in samples if s[ox] is not None]
    gm[ox] = round(sum(vals)/len(vals),3) if vals else None

global_stats = {
    'totalSamples': len(samples), 'totalBoreholes': len(features),
    'incompleteCount': total_incomplete, 'eligibleCount': total_eligible,
    'rejMgO': rej_mgo, 'rejP2O5': rej_p2o5,
    'weightedMeans': gm,
    'meanLSF': round(sum(valid_lsf)/len(valid_lsf),1) if valid_lsf else None,
    'meanSR':  round(sum(valid_sr)/len(valid_sr),2)   if valid_sr  else None,
    'meanAR':  round(sum(valid_ar)/len(valid_ar),2)   if valid_ar  else None,
}

hist_lsf = [round(v,1) for v in valid_lsf if v <= 400]
hist_sr  = [round(v,2) for v in valid_sr  if v <= 30]
hist_ar  = [round(v,2) for v in valid_ar  if v <= 20]

# Build per-sample export for Layer 3
samples_export = []
for s in samples:
    lat, lng = lcc_to_wgs84(s['x'], s['y'])
    lsf, sr, ar = s['lsf'], s['sr'], s['ar']
    samples_export.append({
        'id': s['id'],
        'bhId': borehole_name(s['id']),
        'lat': round(lat, 6),
        'lng': round(lng, 6),
        'lamX': int(s['x']),
        'lamY': int(s['y']),
        'z1': s['z1'],
        'z2': s['z2'],
        'SiO2':  s['SiO2'],
        'Al2O3': s['Al2O3'],
        'Fe2O3': s['Fe2O3'],
        'MgO':   s['MgO'],
        'MnO':   s['MnO'],
        'CaO':   s['CaO'],
        'Na2O':  s['Na2O'],
        'K2O':   s['K2O'],
        'TiO2':  s['TiO2'],
        'P2O5':  s['P2O5'],
        'lsf': round(lsf, 1) if lsf is not None else None,
        'sr':  round(sr, 2)  if sr is not None and math.isfinite(sr) else None,
        'ar':  round(ar, 2)  if ar is not None and math.isfinite(ar) else None,
        'eligible': s['eligible'],
        'incomplete': s['incomplete'],
        'lsfColor': lsf_color(lsf),
        'lsfLabel': lsf_label(lsf)
    })

# ── IDW Interpolated 3D Volume Grid for Layer 3 ──
Z_SURFACE = 650  # reference plane (m a.s.l.)
GRID_SPACING = 100  # metres
SLICE_THICKNESS = 20  # metres
Z_MIN = 300
Z_MAX = 650
SEARCH_RADIUS = 300  # metres
POWER = 2

all_x = [s['x'] for s in samples]
all_y = [s['y'] for s in samples]
min_x = int(min(all_x)) - GRID_SPACING
max_x = int(max(all_x)) + GRID_SPACING
min_y = int(min(all_y)) - GRID_SPACING
max_y = int(max(all_y)) + GRID_SPACING

grid_features = []
cell_count = 0

for z_bottom in range(Z_MIN, Z_MAX, SLICE_THICKNESS):
    z_top = z_bottom + SLICE_THICKNESS
    for gx in range(min_x, max_x + 1, GRID_SPACING):
        for gy in range(min_y, max_y + 1, GRID_SPACING):
            weights = []
            lsf_values = []
            for s in samples:
                if s['z1'] is None or s['z2'] is None:
                    continue
                # Sample must overlap with this depth slice
                if s['z2'] > z_top or s['z1'] < z_bottom:
                    continue
                dx = s['x'] - gx
                dy = s['y'] - gy
                dist = math.sqrt(dx*dx + dy*dy)
                if dist > SEARCH_RADIUS:
                    continue
                w = 1.0 / math.pow(dist + 0.1, POWER)
                weights.append(w)
                lsf_values.append(s['lsf'] if s['lsf'] is not None and math.isfinite(s['lsf']) else 0)
            if len(weights) < 2:
                continue
            total_w = sum(weights)
            if total_w == 0:
                continue
            interp_lsf = sum(l * w for l, w in zip(lsf_values, weights)) / total_w
            if not math.isfinite(interp_lsf):
                continue

            # Build square polygon in Lambert, then convert corners to WGS84
            half = GRID_SPACING / 2
            corners_lcc = [
                (gx - half, gy - half),
                (gx + half, gy - half),
                (gx + half, gy + half),
                (gx - half, gy + half),
                (gx - half, gy - half)
            ]
            wgs84_coords = []
            for cx, cy in corners_lcc:
                lat_c, lng_c = lcc_to_wgs84(cx, cy)
                wgs84_coords.append([round(lng_c, 6), round(lat_c, 6)])

            # Inverted depth trick: lower real elevation = deeper underground
            base = Z_SURFACE - z_top
            height = Z_SURFACE - z_bottom

            grid_features.append({
                'type': 'Feature',
                'geometry': {'type': 'Polygon', 'coordinates': [wgs84_coords]},
                'properties': {
                    'base': round(base, 1),
                    'height': round(height, 1),
                    'lsfColor': lsf_color(interp_lsf),
                    'lsfLabel': lsf_label(interp_lsf),
                    'lsf': round(interp_lsf, 1),
                    'zBottom': z_bottom,
                    'zTop': z_top
                }
            })
            cell_count += 1

grid_geojson = {'type': 'FeatureCollection', 'features': grid_features}
print(f"IDW grid cells: {cell_count}")

js = (
    "// Auto-generated\n"
    "const BOREHOLES_GEOJSON = " + json.dumps(geojson, separators=(',',':')) + ";\n"
    "const DEPOSIT_CENTROID = " + json.dumps(centroid) + ";\n"
    "const GLOBAL_STATS = " + json.dumps(global_stats, separators=(',',':')) + ";\n"
    "const HIST_LSF = " + json.dumps(hist_lsf) + ";\n"
    "const HIST_SR  = " + json.dumps(hist_sr) + ";\n"
    "const HIST_AR  = " + json.dumps(hist_ar) + ";\n"
    "const SAMPLES = " + json.dumps(samples_export, separators=(',',':')) + ";\n"
    "const GRID_GEOJSON = " + json.dumps(grid_geojson, separators=(',',':')) + ";\n"
    "const Z_SURFACE = " + str(Z_SURFACE) + ";\n"
)

with open(r'C:\Users\HP\cement-viz\data.js', 'w', encoding='utf-8') as f:
    f.write(js)

print(f"data.js: {len(js):,} bytes")
print(f"LSF range: {min(valid_lsf):.1f} - {max(valid_lsf):.1f}")
print(f"SR  range: {min(valid_sr):.2f} - {max(valid_sr):.2f}")
print(f"AR  range: {min(valid_ar):.2f} - {max(valid_ar):.2f}")
print("Color distribution:")
for color, label in [('#D04A3C','<90'),('#E89B3C','90-92'),('#4A9A4A','92-98'),('#3B82C4','98-105'),('#6B4FB8','>105')]:
    c = sum(1 for f in features if f['properties']['lsfColor'] == color)
    print(f"  {label}: {c} boreholes  {color}")
