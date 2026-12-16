#!/usr/bin/env python3
"""Bake volumetric clouds (perlin-worley raymarch) a un panorama equirect RGBA.
Se ejecuta offline; el resultado se embebe como textura en index.html.
"""
import numpy as np, math, sys, time
from PIL import Image

# ---------------- ruido 3D tileable ----------------
def h3(ix, iy, iz, seed):
    n = (ix.astype(np.int64) * 374761393 + iy.astype(np.int64) * 668265263 +
         iz.astype(np.int64) * 2147483647 + seed * 362437) & 0xFFFFFFFF
    n = ((n ^ (n >> 13)) * 1274126177) & 0xFFFFFFFF
    n = n ^ (n >> 16)
    return (n & 0xFFFFFF).astype(np.float32) / 16777216.0

def vnoise3(u, v, w, per, seed):
    """u,v,w en [0,1); ruido de valor periodico con `per` celdas."""
    x = u * per; y = v * per; z = w * per
    xi = np.floor(x); yi = np.floor(y); zi = np.floor(z)
    fx = (x - xi).astype(np.float32); fy = (y - yi).astype(np.float32); fz = (z - zi).astype(np.float32)
    xi = xi.astype(np.int32); yi = yi.astype(np.int32); zi = zi.astype(np.int32)
    fx = fx * fx * (3 - 2 * fx); fy = fy * fy * (3 - 2 * fy); fz = fz * fz * (3 - 2 * fz)
    def idx(a, b, c):
        return ((a % per) * per + (b % per)) * per + (c % per)
    c000 = np.take(HASH[seed][0], idx(xi, yi, zi))
    c100 = np.take(HASH[seed][0], idx(xi + 1, yi, zi))
    c010 = np.take(HASH[seed][0], idx(xi, yi + 1, zi))
    c110 = np.take(HASH[seed][0], idx(xi + 1, yi + 1, zi))
    c001 = np.take(HASH[seed][0], idx(xi, yi, zi + 1))
    c101 = np.take(HASH[seed][0], idx(xi + 1, yi, zi + 1))
    c011 = np.take(HASH[seed][0], idx(xi, yi + 1, zi + 1))
    c111 = np.take(HASH[seed][0], idx(xi + 1, yi + 1, zi + 1))
    x00 = c000 + (c100 - c000) * fx; x10 = c010 + (c110 - c010) * fx
    x01 = c001 + (c101 - c001) * fx; x11 = c011 + (c111 - c011) * fx
    y0 = x00 + (x10 - x00) * fy; y1 = x01 + (x11 - x01) * fy
    return y0 + (y1 - y0) * fz

HASH = {}

def build_hash(N=96):
    """Lattice de valores aleatorios periodicos para cada frecuencia usada."""
    per_list = [2, 4, 8, 16, 32, 64]
    for seed in range(64):
        pass
    # generamos perezosamente: HASH[seed] = [array(per^3)]
    rng = np.random.default_rng(7)
    for seed in range(1, 64):
        # todas las per se indexan con la misma tabla grande: usamos per max y recortamos
        pass
    return

# approach simplificado: funcion vnoise con tabla global por (per,seed)

def make_table(per, seed):
    rng = np.random.default_rng(1000 * seed + per)
    return rng.random(per * per * per, dtype=np.float32)

TABLES = {}

def vn(u, v, w, per, seed):
    key = (per, seed)
    if key not in TABLES:
        TABLES[key] = make_table(per, seed)
    tab = TABLES[key]
    x = u * per; y = v * per; z = w * per
    xi = np.floor(x); yi = np.floor(y); zi = np.floor(z)
    fx = (x - xi).astype(np.float32); fy = (y - yi).astype(np.float32); fz = (z - zi).astype(np.float32)
    xi = xi.astype(np.int32); yi = yi.astype(np.int32); zi = zi.astype(np.int32)
    fx = fx * fx * (3 - 2 * fx); fy = fy * fy * (3 - 2 * fy); fz = fz * fz * (3 - 2 * fz)
    p = per
    def ix(a, b, c):
        return ((a % p) * p + (b % p)) * p + (c % p)
    c000 = tab[ix(xi, yi, zi)]; c100 = tab[ix(xi + 1, yi, zi)]
    c010 = tab[ix(xi, yi + 1, zi)]; c110 = tab[ix(xi + 1, yi + 1, zi)]
    c001 = tab[ix(xi, yi, zi + 1)]; c101 = tab[ix(xi + 1, yi, zi + 1)]
    c011 = tab[ix(xi, yi + 1, zi + 1)]; c111 = tab[ix(xi + 1, yi + 1, zi + 1)]
    x00 = c000 + (c100 - c000) * fx; x10 = c010 + (c110 - c010) * fx
    x01 = c001 + (c101 - c001) * fx; x11 = c011 + (c111 - c011) * fx
    y0 = x00 + (x10 - x00) * fy; y1 = x01 + (x11 - x01) * fy
    return y0 + (y1 - y0) * fz

def fbm(u, v, w, freq, octs, seed):
    s = 0.0; amp = 0.5; tot = 0.0; f = freq
    for i in range(octs):
        s = s + amp * vn(u, v, w, f, seed + i * 7)
        tot += amp; amp *= 0.5; f *= 2
    return s / tot

def worley(u, v, w, cells, seed):
    x = u * cells; y = v * cells; z = w * cells
    xi = np.floor(x).astype(np.int32); yi = np.floor(y).astype(np.int32); zi = np.floor(z).astype(np.int32)
    fx = (x - xi).astype(np.float32); fy = (y - yi).astype(np.float32); fz = (z - zi).astype(np.float32)
    best = np.full(x.shape, 9.0, dtype=np.float32)
    rng = np.random.default_rng(1000 * seed + cells)
    tab = rng.random((cells, cells, cells, 3), dtype=np.float32)
    for dz in (-1, 0, 1):
        for dy in (-1, 0, 1):
            for dx in (-1, 0, 1):
                cx = xi + dx; cy = yi + dy; cz = zi + dz
                w0 = cx % cells; w1 = cy % cells; w2 = cz % cells
                px = cx + tab[w0, w1, w2, 0] - x + fx
                # nota: x = xi + fx, asi que px = (cx - xi) + offset ; usamos directamente:
                ddx = (dx + tab[w0, w1, w2, 0]) - fx
                ddy = (dy + tab[w0, w1, w2, 1]) - fy
                ddz = (dz + tab[w0, w1, w2, 2]) - fz
                d2 = ddx * ddx + ddy * ddy + ddz * ddz
                best = np.minimum(best, d2)
    return np.minimum(1.0, np.sqrt(best))

# ---------------- campo de nubes ----------------
def build_field(N=96):
    """R (perlin-worley), G (detalle), B (weather) en volumen N^3 tileable."""
    t = time.time()
    lin = (np.arange(N, dtype=np.float32) + 0.5) / N
    U = np.repeat(lin[:, None], N, axis=1)
    V = np.repeat(lin[None, :], N, axis=0)
    B_ = np.empty((N, N, N), dtype=np.float32)
    D_ = np.empty_like(B_)
    for k in range(N):
        w = np.float32(lin[k])
        per = fbm(U, V, w, 4, 5, 11)
        w1 = 1.0 - worley(U, V, w, 4, 3)
        w2 = 1.0 - worley(U, V, w, 9, 7)
        B_[k] = w1 * 0.55 + w2 * 0.28 + per * 0.30
        D_[k] = fbm(U, V, w, 16, 2, 101)
    print("field", round(time.time() - t, 1), "s", float(B_.min()), float(B_.max()), float(B_.mean()))
    return np.clip(B_, 0, 1), np.clip(D_, 0, 1)


# ---------------- raymarch ----------------
B = 700.0
TOP = 2450.0
TILE = 9000.0
VTILE = 2800.0
SIGMA = 0.0045
EL_LO = 0.0
EL_HI = math.radians(55.0)

def smoothstep(a, b, x):
    t = np.clip((x - a) / (b - a), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)

def trilinear(vol, u, v, w):
    N = vol.shape[0]
    x = u * N; y = v * N; z = w * N
    x0 = np.floor(x); y0 = np.floor(y); z0 = np.floor(z)
    fx = (x - x0).astype(np.float32); fy = (y - y0).astype(np.float32); fz = (z - z0).astype(np.float32)
    x0 = x0.astype(np.int32) % N; y0 = y0.astype(np.int32) % N; z0 = z0.astype(np.int32) % N
    x1 = (x0 + 1) % N; y1 = (y0 + 1) % N; z1 = (z0 + 1) % N
    N2 = N * N
    flat = vol.reshape(-1)
    def g(a, b, c): return np.take(flat, a * N2 + b * N + c)
    c000 = g(x0, y0, z0); c100 = g(x1, y0, z0); c010 = g(x0, y1, z0); c110 = g(x1, y1, z0)
    c001 = g(x0, y0, z1); c101 = g(x1, y0, z1); c011 = g(x0, y1, z1); c111 = g(x1, y1, z1)
    x00 = c000 + (c100 - c000) * fx; x10 = c010 + (c110 - c010) * fx
    x01 = c001 + (c101 - c001) * fx; x11 = c011 + (c111 - c011) * fx
    y0v = x00 + (x10 - x00) * fy; y1v = x01 + (x11 - x01) * fy
    return y0v + (y1v - y0v) * fz

def bilinear2(tex, u, v):
    N = tex.shape[0]
    x = u * N; y = v * N
    x0 = np.floor(x); y0 = np.floor(y)
    fx = (x - x0).astype(np.float32); fy = (y - y0).astype(np.float32)
    x0 = x0.astype(np.int32) % N; y0 = y0.astype(np.int32) % N
    x1 = (x0 + 1) % N; y1 = (y0 + 1) % N
    flat = tex.reshape(-1)
    c00 = np.take(flat, x0 * N + y0); c10 = np.take(flat, x1 * N + y0)
    c01 = np.take(flat, x0 * N + y1); c11 = np.take(flat, x1 * N + y1)
    a = c00 + (c10 - c00) * fx; b = c01 + (c11 - c01) * fx
    return a + (b - a) * fy

# climate params segun la hora (igual que computeEnv de index.html)
def hg(mu, g):
    g2 = g * g
    return (1.0 - g2) / (12.566 * np.power(1.0 + g2 - 2.0 * g * mu, 1.5))

def env_for(hour):
    ang = math.pi * (hour - 6) / 12
    el = math.sin(ang) * 1.02
    az = ((hour - 12) / 12) * math.pi * 1.05
    sun = np.array([math.sin(az) * math.cos(el), math.sin(el), -math.cos(az) * math.cos(el)], dtype=np.float32)
    sinE = float(sun[1])
    def ss(a, b, x):
        t = min(1.0, max(0.0, (x - a) / (b - a)))
        return t * t * (3.0 - 2.0 * t)
    wDay = ss(0.04, 0.34, sinE)
    wNight = 1 - ss(-0.10, 0.02, sinE)
    wSet = max(0.0, 1 - wDay - wNight)
    zen = np.array([0.050, 0.165, 0.460]) * wDay + np.array([0.030, 0.050, 0.185]) * wSet + np.array([0.0016, 0.0032, 0.010]) * wNight
    hor = np.array([0.380, 0.560, 0.790]) * wDay + np.array([0.500, 0.210, 0.090]) * wSet + np.array([0.008, 0.014, 0.030]) * wNight
    tint = np.array([1.0, 0.36, 0.10])
    k = ss(0.0, 0.25, sinE); tint = tint * (1 - k) + np.array([1.0, 0.76, 0.50]) * k
    k = ss(0.20, 0.55, sinE); tint = tint * (1 - k) + np.array([1.0, 0.97, 0.90]) * k
    sunI = ss(-0.03, 0.18, sinE)
    sunCol = tint * sunI
    moonTint = np.array([0.55, 0.68, 0.95]) * (0.26 * wNight)
    return dict(sun=sun.astype(np.float32), sunCol=sunCol.astype(np.float32), zen=zen.astype(np.float32),
                hor=hor.astype(np.float32), nightF=np.float32(wNight), moonTint=moonTint.astype(np.float32))

def aces(x):
    a = 2.51; b = 0.03; c = 2.43; d = 0.59; e = 0.14
    return np.clip((x * (a * x + b)) / (x * (c * x + d) + e), 0.0, 1.0)

def render_strip(FB, FD, WX, env, rows, W, H, steps=48):
    az = (np.arange(W, dtype=np.float32) + 0.5) / W * (2 * math.pi) - math.pi
    el = EL_LO + (np.arange(rows[0], rows[1], dtype=np.float32) + 0.5) / H * (EL_HI - EL_LO)
    AZ, EL = np.meshgrid(az, el)
    ce = np.cos(EL); se = np.sin(EL)
    rd = np.stack([np.sin(AZ) * ce, se, -np.cos(AZ) * ce], axis=0).astype(np.float32)
    sun = env['sun']
    t0 = (B - 3.0) / np.maximum(rd[1], 1e-4)
    t1 = (TOP - 3.0) / np.maximum(rd[1], 1e-4)
    t1 = np.minimum(t1, t0 + 16000.0)
    trans = np.ones(AZ.shape, dtype=np.float32)
    acc = np.zeros((3,) + AZ.shape, dtype=np.float32)
    mu = rd[0] * sun[0] + rd[1] * sun[1] + rd[2] * sun[2]
    phase = 0.62 * hg(mu, 0.66) + 0.38 * hg(mu, -0.18)
    phMix = 0.22 + 0.78 * np.clip(phase * 3.0, 0, 1)
    silver = 1.0 + 2.2 * np.power(np.maximum(mu, 0.0), 12.0)
    sunC = env['sunCol'] * (3.4 + 1.8 * float(max(sun[1], 0.0)))
    ambC = (env['hor'] * 0.55 + env['zen'] * 0.45) * (0.42 * (1 - 0.86 * env['nightF'])) + env['moonTint'] * 1.4
    u = (np.arange(steps, dtype=np.float32) + 0.5) / steps
    ratio = (t1 / np.maximum(t0, 1.0))
    for i in range(steps):
        ti = t0 * np.power(ratio, u[i])
        dt = t0 * (np.power(ratio, u[min(i + 1, steps - 1)]) - np.power(ratio, u[i]))
        if i == steps - 1:
            dt = t1 - ti
        px = rd[0] * ti; py = 3.0 + rd[1] * ti; pz = rd[2] * ti
        h = (py - B) / (TOP - B)
        base = trilinear(FB, px / TILE, py / VTILE, pz / TILE)
        det = trilinear(FD, px / (TILE * 0.26), py / (VTILE * 0.26), pz / (TILE * 0.26))
        wx = bilinear2(WX, px / 60000.0, pz / 60000.0)
        cov = 0.14 + 0.46 * wx
        th = 1.0 - cov * 0.86
        sh0 = smoothstep(th, th + 0.09, base)
        shape = np.clip(sh0 - (1.0 - sh0) * 0.55 * (1.0 - det), 0.0, 1.0)
        prof = smoothstep(0.0, 0.13, h) * (1.0 - smoothstep(0.55, 1.0, h))
        dens = shape * prof
        # luz: 3 muestras hacia el sol
        od = 0.0
        for dist, wt in ((140.0, 1.0), (420.0, 1.25), (1100.0, 1.6)):
            qx = px + sun[0] * dist; qy = py + sun[1] * dist; qz = pz + sun[2] * dist
            hh = (qy - B) / (TOP - B)
            b2 = trilinear(FB, qx / TILE, qy / VTILE, qz / TILE)
            w2 = bilinear2(WX, qx / 60000.0, qz / 60000.0)
            c2 = 0.14 + 0.46 * w2
            t2 = 1.0 - c2 * 0.86
            s2 = smoothstep(t2, t2 + 0.09, b2)
            p2 = smoothstep(0.0, 0.13, hh) * (1.0 - smoothstep(0.55, 1.0, hh))
            od = od + wt * s2 * p2
        sunT = 0.62 * np.exp(-od * 3.2) + 0.26 * np.exp(-od * 1.2) + 0.12 * np.exp(-od * 0.40)
        a = 1.0 - np.exp(-dens * dt * SIGMA)
        lcol0 = sunC[0] * (sunT * phMix * silver * (0.45 + 0.55 * h)) + ambC[0] * (0.35 + 0.45 * h) * (0.55 + 0.45 * shape)
        lcol1 = sunC[1] * (sunT * phMix * silver * (0.45 + 0.55 * h)) + ambC[1] * (0.35 + 0.45 * h) * (0.55 + 0.45 * shape)
        lcol2 = sunC[2] * (sunT * phMix * silver * (0.45 + 0.55 * h)) + ambC[2] * (0.35 + 0.45 * h) * (0.55 + 0.45 * shape)
        w = trans * a
        acc[0] += w * lcol0; acc[1] += w * lcol1; acc[2] += w * lcol2
        trans *= 1.0 - a
    return acc, trans

def render_pano(FB, FD, WX, hour, W, H, out, rows_chunk=96, steps=48):
    t0 = time.time()
    env = env_for(hour)
    img = np.zeros((H, W, 4), dtype=np.uint8)
    for r0 in range(0, H, rows_chunk):
        r1 = min(H, r0 + rows_chunk)
        acc, trans = render_strip(FB, FD, WX, env, (r0, r1), W, H, steps)
        alpha = 1.0 - trans
        col = acc / np.maximum(alpha, 1e-4)
        col = aces(col)
        col = np.power(col, 1 / 2.2)
        a8 = np.clip(alpha, 0, 1)
        strip = np.stack([col[0], col[1], col[2], a8], axis=-1)
        img[r0:r1] = np.clip(strip * 255.0 + 0.5, 0, 255).astype(np.uint8)
        print(f"  rows {r0}-{r1}  {time.time()-t0:.0f}s", flush=True)
    # el panorama se guarda con la elevacion 0 arriba (fila 0 = EL_LO) -> invertimos para que arriba sea EL_HI
    img = img[::-1]
    Image.fromarray(img, 'RGBA').save(out)
    print("saved", out, f"{time.time()-t0:.0f}s", flush=True)

if __name__ == '__main__':
    W = int(sys.argv[1]) if len(sys.argv) > 1 else 1024
    H = int(sys.argv[2]) if len(sys.argv) > 2 else 128
    hour = float(sys.argv[3]) if len(sys.argv) > 3 else 13.0
    out = sys.argv[4] if len(sys.argv) > 4 else 'pano_test.png'
    steps = int(sys.argv[5]) if len(sys.argv) > 5 else 48
    t0 = time.time()
    FB, FD = build_field(96)
    lin = (np.arange(256, dtype=np.float32) + 0.5) / 256
    XX, YY = np.meshgrid(lin, lin)
    WX = fbm(XX, YY, np.float32(0.5), 3, 4, 501).astype(np.float32)
    WX = np.clip((WX - 0.5) * 2.2 + 0.5, 0, 1)
    print("setup", round(time.time() - t0, 1), "s", flush=True)
    render_pano(FB, FD, WX, hour, W, H, out, rows_chunk=32, steps=steps)
