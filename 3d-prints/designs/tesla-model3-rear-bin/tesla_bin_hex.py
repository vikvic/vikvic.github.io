"""Tesla Model 3 rear-console trash bin -- rounded, thin-wall rebuild with hex cutouts (SDF + marching cubes).
Hex through-holes (flat-top, so the top of each hole is a short bridge -> no supports) on both side walls,
the front wall, the console-side (back) wall and the base, inside solid frames. The back face keeps its
original plane, R10 corners, sharp bottom edge and top outline; holes sit inside a solid border.
Usage: python3 tesla_bin_rounded.py OUT.stl [T_WALL] [H]
The console-side (+Y, tall slanted) face is kept exactly as the original: same plane, same R10 corners,
same sharp bottom edge, same scooped/eared top outline (measured from the original mesh; table inlined below).
Keeps the original outer envelope (same front/back/side planes and floor, 240 x 204 x 200 mm),
replaces the 5 mm infilled walls with a single solid T_WALL shell (default 1.8 mm), and rounds:
  - vertical outer corners R_V, bottom edges R_B as a 45-degree "teardrop" (no supports),
  - every wall top edge as a full half-round (bullnose), rim corners blended with smooth-max.
Prints upright (floor on bed), no supports. Needs a 256 mm bed (Bambu P1/X1/P2S/A1).
"""
import sys, numpy as np, trimesh
from skimage.measure import marching_cubes
import shapely
from shapely.geometry import Polygon
from scipy.interpolate import PchipInterpolator, RegularGridInterpolator

OUT = sys.argv[1]

T = float(sys.argv[2]) if len(sys.argv) > 2 else 1.8     # wall / floor thickness (mm)
H = float(sys.argv[3]) if len(sys.argv) > 3 else 0.4     # voxel size (mm)
R_V = 12.0       # vertical outer corner radius (front corners)
R_VB = 10.0      # back (console-side) corners: original radius, unchanged
R_IN = 6.0       # inner fillet where the back wall meets the floor (inside only)
K_BACK = 2.0     # small blend where the back rim meets the side-wall top (keeps the ear outline)
R_B = 10.0       # bottom outer edge radius (teardrop-limited to 45 deg)
HEX_S = float(sys.argv[4]) if len(sys.argv) > 4 else 10.0   # hole size across flats
HEX_W = float(sys.argv[5]) if len(sys.argv) > 5 else 3.0    # strut width between holes
HEX_RR = 1.2      # hole corner radius
K_HOLE = 0.8      # hole edge rounding
FRAME = 5.0       # solid border beyond the rounded edges
K_RIM = 6.0      # smooth-max blend for rim corners
HT = T / 2

# ---- outer envelope (measured from the original mesh)
ZB = -100.0
def yF(z): return -101.97 + 0.09375 * (z - ZB)   # outer front face
def yB(z): return 58.03 + 0.225 * (z - ZB)       # outer back face
nF = np.hypot(1, 0.09375); nB = np.hypot(1, 0.225)
XO = 120.0

def round_isect(a, b, r):
    """Exact-ish SDF of intersection of two orthogonal half-spaces with edge radius r."""
    qa, qb = a + r, b + r
    return np.sqrt(np.maximum(qa, 0) ** 2 + np.maximum(qb, 0) ** 2) + np.minimum(np.maximum(qa, qb), 0) - r

def smax(a, b, k):
    h = np.maximum(k - np.abs(a - b), 0) / k
    return np.maximum(a, b) + h * h * k / 4

# ---- top trims (keep-region SDFs, >0 = removed), lowered by HT so the bullnose tops out at the original height
# side wall top profile in YZ: flat at the front posts, original slope, rounded crest at z=100
pts = [(-400, 64), (-80, 64), (-32, 91.4), (-24, 94.8), (-16, 97.4), (-8, 99.05), (0, 99.9), (8, 100), (400, 100)]
top = Polygon(pts + [(400, -400), (-400, -400)])
top = top.buffer(8, join_style=1).buffer(-8, join_style=1)          # round the concave kink at y=-80
top = shapely.affinity.translate(top, 0, -HT)
# back wall (console side) top outline: original outer-face outline sampled 0.3 mm in from the face
# (inlined table bt).  Our 1.8 mm bullnose sits 0.23 mm below its peak at s=0.3,
# so peak = outline + 0.23 -> trim line = peak - HT.  Past the corner start, follow the wall-centre outline,
# then rise steeply so the side-wall top governs beyond the back corner.
bt = np.array([[0.0, 49.762, 50.497, 51.173], [0.5, 49.762, 50.497, 51.173], [1.0, 49.762, 50.497, 51.173], [1.5, 49.762, 50.497, 51.173], [2.0, 49.762, 50.497, 51.173], [2.5, 49.762, 50.497, 51.173], [3.0, 49.762, 50.497, 51.173], [3.5, 49.762, 50.497, 51.173], [4.0, 49.762, 50.497, 51.173], [4.5, 49.762, 50.497, 51.173], [5.0, 49.762, 50.497, 51.173], [5.5, 49.762, 50.497, 51.173], [6.0, 49.762, 50.497, 51.173], [6.5, 49.762, 50.497, 51.173], [7.0, 49.762, 50.497, 51.173], [7.5, 49.762, 50.497, 51.173], [8.0, 49.762, 50.497, 51.173], [8.5, 49.762, 50.497, 51.173], [9.0, 49.762, 50.497, 51.173], [9.5, 49.762, 50.497, 51.173], [10.0, 49.762, 50.497, 51.173], [10.5, 49.762, 50.497, 51.173], [11.0, 49.762, 50.497, 51.173], [11.5, 49.762, 50.497, 51.173], [12.0, 49.762, 50.497, 51.173], [12.5, 49.762, 50.497, 51.173], [13.0, 49.762, 50.497, 51.173], [13.5, 49.762, 50.497, 51.173], [14.0, 49.762, 50.497, 51.173], [14.5, 49.762, 50.497, 51.173], [15.0, 49.762, 50.497, 51.173], [15.5, 49.762, 50.497, 51.173], [16.0, 49.762, 50.497, 51.173], [16.5, 49.762, 50.497, 51.173], [17.0, 49.762, 50.497, 51.173], [17.5, 49.762, 50.497, 51.173], [18.0, 49.762, 50.497, 51.173], [18.5, 49.762, 50.497, 51.173], [19.0, 49.762, 50.497, 51.173], [19.5, 49.762, 50.497, 51.173], [20.0, 49.762, 50.497, 51.173], [20.5, 49.762, 50.497, 51.173], [21.0, 49.762, 50.497, 51.173], [21.5, 49.762, 50.497, 51.173], [22.0, 49.762, 50.497, 51.173], [22.5, 49.762, 50.497, 51.173], [23.0, 49.762, 50.497, 51.173], [23.5, 49.762, 50.497, 51.173], [24.0, 49.762, 50.497, 51.173], [24.5, 49.762, 50.497, 51.173], [25.0, 49.762, 50.497, 51.173], [25.5, 49.762, 50.497, 51.173], [26.0, 49.762, 50.497, 51.173], [26.5, 49.762, 50.497, 51.173], [27.0, 49.762, 50.497, 51.173], [27.5, 49.762, 50.497, 51.173], [28.0, 49.762, 50.497, 51.173], [28.5, 49.762, 50.497, 51.173], [29.0, 49.762, 50.497, 51.173], [29.5, 49.762, 50.497, 51.173], [30.0, 49.762, 50.497, 51.173], [30.5, 49.762, 50.497, 51.173], [31.0, 49.762, 50.497, 51.173], [31.5, 49.762, 50.497, 51.173], [32.0, 49.762, 50.497, 51.173], [32.5, 49.762, 50.497, 51.173], [33.0, 49.762, 50.497, 51.173], [33.5, 49.762, 50.497, 51.173], [34.0, 49.762, 50.497, 51.173], [34.5, 49.762, 50.497, 51.173], [35.0, 49.762, 50.497, 51.173], [35.5, 49.762, 50.497, 51.173], [36.0, 49.762, 50.497, 51.173], [36.5, 49.762, 50.497, 51.173], [37.0, 49.762, 50.497, 51.173], [37.5, 49.762, 50.497, 51.173], [38.0, 49.762, 50.497, 51.173], [38.5, 49.762, 50.497, 51.173], [39.0, 49.762, 50.497, 51.173], [39.5, 49.762, 50.497, 51.173], [40.0, 49.762, 50.497, 51.173], [40.5, 49.762, 50.497, 51.173], [41.0, 49.762, 50.497, 51.173], [41.5, 49.762, 50.497, 51.173], [42.0, 49.762, 50.497, 51.173], [42.5, 49.762, 50.497, 51.173], [43.0, 49.762, 50.497, 51.173], [43.5, 49.762, 50.497, 51.173], [44.0, 49.762, 50.497, 51.173], [44.5, 49.762, 50.497, 51.173], [45.0, 49.762, 50.497, 51.173], [45.5, 49.762, 50.497, 51.173], [46.0, 49.762, 50.497, 51.173], [46.5, 49.762, 50.497, 51.173], [47.0, 49.763, 50.497, 51.173], [47.5, 49.763, 50.497, 51.173], [48.0, 49.763, 50.497, 51.173], [48.5, 49.763, 50.497, 51.173], [49.0, 49.763, 50.497, 51.173], [49.5, 49.766, 50.5, 51.176], [50.0, 49.77, 50.506, 51.182], [50.5, 49.783, 50.518, 51.195], [51.0, 49.799, 50.535, 51.212], [51.5, 49.825, 50.561, 51.238], [52.0, 49.852, 50.589, 51.267], [52.5, 49.891, 50.628, 51.306], [53.0, 49.931, 50.669, 51.346], [53.5, 49.98, 50.719, 51.398], [54.0, 50.033, 50.773, 51.451], [54.5, 50.094, 50.834, 51.514], [55.0, 50.16, 50.902, 51.581], [55.5, 50.232, 50.974, 51.656], [56.0, 50.311, 51.056, 51.736], [56.5, 50.395, 51.139, 51.823], [57.0, 50.487, 51.234, 51.917], [57.5, 50.582, 51.331, 52.015], [58.0, 50.688, 51.438, 52.123], [58.5, 50.796, 51.549, 52.233], [59.0, 50.914, 51.667, 52.355], [59.5, 51.037, 51.793, 52.479], [60.0, 51.166, 51.923, 52.613], [60.5, 51.303, 52.063, 52.752], [61.0, 51.444, 52.207, 52.899], [61.5, 51.595, 52.36, 53.053], [62.0, 51.749, 52.519, 53.212], [62.5, 51.915, 52.685, 53.382], [63.0, 52.085, 52.859, 53.554], [63.5, 52.263, 53.037, 53.739], [64.0, 52.448, 53.228, 53.928], [64.5, 52.639, 53.422, 54.126], [65.0, 52.84, 53.626, 54.331], [65.5, 53.045, 53.837, 54.542], [66.0, 53.262, 54.054, 54.765], [66.5, 53.484, 54.283, 54.993], [67.0, 53.714, 54.517, 55.232], [67.5, 53.954, 54.761, 55.478], [68.0, 54.199, 55.014, 55.731], [68.5, 54.457, 55.272, 55.996], [69.0, 54.721, 55.544, 56.267], [69.5, 54.993, 55.822, 56.55], [70.0, 55.277, 56.109, 56.842], [70.5, 55.567, 56.408, 57.14], [71.0, 55.868, 56.715, 57.454], [71.5, 56.18, 57.032, 57.775], [72.0, 56.499, 57.361, 58.105], [72.5, 56.832, 57.699, 58.45], [73.0, 57.174, 58.049, 58.804], [73.5, 57.525, 58.412, 59.169], [74.0, 57.891, 58.784, 59.549], [74.5, 58.268, 59.168, 59.939], [75.0, 58.654, 59.568, 60.341], [75.5, 59.056, 59.98, 60.761], [76.0, 59.472, 60.403, 61.193], [76.5, 59.899, 60.844, 61.637], [77.0, 60.339, 61.3, 62.1], [77.5, 60.799, 61.771, 62.58], [78.0, 61.272, 62.257, 63.075], [78.5, 61.761, 62.761, 63.587], [79.0, 62.265, 63.286, 64.12], [79.5, 62.793, 63.83, 64.675], [80.0, 63.339, 64.394, 65.251], [80.5, 63.904, 64.98, 65.85], [81.0, 64.491, 65.589, 66.473], [81.5, 65.101, 66.224, 67.123], [82.0, 65.736, 66.889, 67.803], [82.5, 66.401, 67.584, 68.514], [83.0, 67.097, 68.313, 69.262], [83.5, 67.824, 69.078, 70.051], [84.0, 68.588, 69.883, 70.884], [84.5, 69.391, 70.736, 71.768], [85.0, 70.239, 71.644, 72.711], [85.5, 71.141, 72.613, 73.72], [86.0, 72.104, 73.647, 74.783], [86.5, 73.133, 74.72, 75.856], [87.0, 74.204, 75.793, 76.907], [87.5, 75.277, 76.828, 77.891], [88.0, 76.322, 77.792, 78.813], [88.5, 77.293, 78.698, 79.683], [89.0, 78.202, 79.551, 80.507], [89.5, 79.059, 80.36, 81.29], [90.0, 79.871, 81.131, 82.037], [90.5, 80.643, 81.865, 82.75], [91.0, 81.378, 82.566, 83.433], [91.5, 82.079, 83.238, 84.088], [92.0, 82.751, 83.881, 84.716], [92.5, 83.393, 84.5, 85.318], [93.0, 84.011, 85.095, 85.898], [93.5, 84.604, 85.667, 86.459], [94.0, 85.175, 86.219, 87.001], [94.5, 85.726, 86.749, 87.523], [95.0, 86.255, 87.262, 88.025], [95.5, 86.766, 87.758, 88.512], [96.0, 87.261, 88.236, 88.984], [96.5, 87.737, 88.698, 89.441], [97.0, 88.197, 89.146, 89.88], [97.5, 88.643, 89.58, 90.308], [98.0, 89.075, 89.998, 90.724], [98.5, 89.491, 90.404, 91.122], [99.0, 89.894, 90.8, 91.51], [99.5, 90.286, 91.181, 91.889], [100.0, 90.667, 91.549, 92.252], [100.5, 91.032, 91.908, 92.605], [101.0, 91.386, 92.257, 92.95], [101.5, 91.732, 92.592, 93.28], [102.0, 92.066, 92.918, 93.602], [102.5, 92.387, 93.235, 93.915], [103.0, 92.7, 93.54, 94.215], [103.5, 93.005, 93.836, 94.509], [104.0, 93.296, 94.124, 94.791], [104.5, 93.579, 94.401, 95.065], [105.0, 93.855, 94.669, 95.333], [105.5, 94.118, 94.93, 95.587], [106.0, 94.374, 95.18, 95.836], [106.5, 94.624, 95.422, 96.076], [107.0, 94.86, 95.658, 96.307], [107.5, 95.091, 95.882, 96.532], [108.0, 95.314, 96.101, 96.746], [108.5, 95.526, 96.312, 96.955], [109.0, 95.732, 96.514, 97.155], [109.5, 95.928, 96.709, 97.349], [110.0, 96.108, 96.88, 97.535], [110.5, 96.231, 97.024, 97.713], [111.0, 96.3, 97.134, 97.882], [111.5, 96.298, 97.212, 98.041], [112.0, 96.181, 97.249, 98.181], [112.5, np.nan, 97.239, 98.299], [113.0, np.nan, 97.163, 98.389], [113.5, np.nan, 96.99, 98.446], [114.0, np.nan, 96.572, 98.464], [114.5, np.nan, np.nan, 98.432], [115.0, np.nan, np.nan, 98.343], [115.5, np.nan, np.nan, 98.172], [116.0, np.nan, np.nan, 97.874], [116.5, np.nan, np.nan, 97.252], [117.0, np.nan, np.nan, np.nan], [117.5, np.nan, np.nan, np.nan], [118.0, np.nan, np.nan, np.nan], [118.5, np.nan, np.nan, np.nan], [119.0, np.nan, np.nan, np.nan], [119.5, np.nan, np.nan, np.nan], [120.0, np.nan, np.nan, np.nan]])  # x>=0: x, z@s=0.3, z@s=0.9, z@s=2.5 (rays down the original back face)
bt = bt[bt[:, 0] >= 0]
xa = bt[:, 0]; z03 = bt[:, 1]; z25 = bt[:, 3]
sel = (xa <= 111) & np.isfinite(z03)
off = (z25 - z03)[xa == 111][0]
sel2 = (xa > 111) & (xa <= 116.5) & np.isfinite(z25)
bx = np.r_[xa[sel], xa[sel2], 118.0, 120.0, 130.0]
bpk = np.r_[z03[sel] + 0.23, z25[sel2] - off + 0.23, 104.0, 110.0, 140.0]
bfun = PchipInterpolator(bx, bpk - HT); dbfun = bfun.derivative()
# front notch: remove |x|<=100, z>=2 (minus HT), bottom corners R=10
FN_X, FN_Z, FN_R = 100.0, 2.0 - HT, 10.0

# ---- grid
x = np.arange(-123.0137, 123 + H, H); y = np.arange(-105.0291, 107 + H, H); z = np.arange(-103.0173, 103 + H, H)   # irrational-ish offsets: no surface lands exactly on a sample
print('grid', len(x), len(y), len(z))
YY, ZZ = np.meshgrid(y, z, indexing='ij')
P = shapely.points(YY.ravel(), ZZ.ravel())
d = shapely.distance(top.boundary, P); inside = shapely.contains(top, P)
GTOP = np.where(inside, -d, d).reshape(YY.shape)                 # (ny, nz)
XX2, ZZ2 = np.meshgrid(x, z, indexing='ij')
ax_ = np.abs(XX2)
GBACK = (ZZ2 - bfun(ax_)) / np.sqrt(1 + dbfun(ax_) ** 2)         # (nx, nz)
dn = round_isect(ax_ - FN_X, FN_Z - ZZ2, FN_R)                    # SDF of removed notch
GFRONT = -dn


# ---- hex cutouts
HD = HEX_S + HEX_W; HA = HEX_S / 2; HRC = HEX_S / np.sqrt(3)       # pitch, apothem, circumradius
def hex_sdf(px, py, r):
    """iq hexagon, flat top/bottom, apothem r."""
    kx, ky, kz = -0.8660254, 0.5, 0.57735027
    px = np.abs(px); py = np.abs(py)
    dd = np.minimum(kx * px + ky * py, 0)
    px = px - 2 * dd * kx; py = py - 2 * dd * ky
    px = px - np.clip(px, -kz * r, kz * r); py = py - r
    return np.sqrt(px * px + py * py) * np.sign(py)
def nearest_center(u, v, u0, v0):
    """flat-top hex lattice: neighbours above/below at HD, diagonals at +-30 deg."""
    sx = np.sqrt(3) * HD
    ua = np.round((u - u0) / sx) * sx + u0; va = np.round((v - v0) / HD) * HD + v0
    ub = np.round((u - u0 - sx / 2) / sx) * sx + u0 + sx / 2; vb = np.round((v - v0 - HD / 2) / HD) * HD + v0 + HD / 2
    useb = (u - ub) ** 2 + (v - vb) ** 2 < (u - ua) ** 2 + (v - va) ** 2
    return np.where(useb, ub, ua), np.where(useb, vb, va)
def holes(u, v, u0, v0, zone):
    uc, vc = nearest_center(u, v, u0, v0)
    h = hex_sdf(u - uc, v - vc, HA - HEX_RR) - HEX_RR
    return np.where(zone(uc, vc), h, 1e3)
GTOP_I = RegularGridInterpolator((y, z), GTOP, bounds_error=False, fill_value=1e3)
def gtop(yy, zz): return GTOP_I(np.stack([yy.ravel(), zz.ravel()], -1)).reshape(yy.shape)
M = FRAME + HRC
def side_zone(yc, zc):          # side walls: u=y, v=z
    return (((yF(zc) - yc) / nF <= -(R_V + M)) & ((yc - yB(zc)) / nB <= -(R_VB + M)) &
            (zc >= ZB + R_B + M) & (gtop(yc, zc) <= -M))
def front_zone(xc, zc):         # front wall: u=x, v=z
    dn_c = round_isect(np.abs(xc) - FN_X, FN_Z - zc, FN_R)
    return ((np.abs(xc) <= XO - R_V - M) & (zc >= ZB + R_B + M) & (dn_c >= M) &
            (gtop(yF(zc) + 0.9, zc) <= -M))
def floor_zone(xc, yc):         # base: u=x, v=y
    return ((np.abs(xc) <= XO - R_B - M) & (yc >= yF(ZB) + R_B + M) & (yc <= yB(ZB) - (R_IN + T) - M))
def back_zone(xc, vc):          # back wall: u=x, v=along-face distance (z*nB)
    zc = vc / nB; ax = np.abs(xc)
    gb_c = (zc - bfun(ax)) / np.sqrt(1 + dbfun(ax) ** 2)
    return (ax <= XO - R_VB - M) & (zc >= ZB + R_IN + T + M) & (gb_c * nB <= -M)
Y_MID_SIDE = 0.5 * (yF(0) + yB(0))
def cut(S, X3, Y3, Z3):
    H = np.full(S.shape, 1e3, np.float64)
    m = np.abs(X3) >= XO - T - 3
    if m.any(): H[m] = np.minimum(H[m], holes(Y3[m], Z3[m], Y_MID_SIDE, 0.0, side_zone))
    m = Y3 <= yF(Z3) + T + 3
    if m.any(): H[m] = np.minimum(H[m], holes(X3[m], Z3[m], 0.0, -40.0, front_zone))
    m = Y3 >= yB(Z3) - T - 3
    if m.any(): H[m] = np.minimum(H[m], holes(X3[m], Z3[m] * nB, 0.0, 0.0, back_zone))
    m = Z3 <= ZB + T + 3
    if m.any(): H[m] = np.minimum(H[m], holes(X3[m], Y3[m], 0.0, 0.5 * (yF(ZB) + yB(ZB)), floor_zone))
    return smax(S, -H, K_HOLE)

verts_all, faces_all, nv = [], [], 0
SL = 40
for k0 in range(0, len(z) - 1, SL - 1):
    k1 = min(k0 + SL, len(z))
    zz = z[k0:k1]
    X3, Y3, Z3 = np.meshgrid(x, y, zz, indexing='ij')
    dF = (yF(Z3) - Y3) / nF
    dB = (Y3 - yB(Z3)) / nB
    dX = np.abs(X3) - XO
    dWF = round_isect(dF, dX, R_V)                                # front + sides, R12 corners
    dWB = round_isect(dB, dX, R_VB)                               # back + sides, original R10 corners
    dZ = ZB - Z3
    rb = R_B * np.clip((-dB - 1.0) / 20.0, 0, 1)                  # bottom radius tapers to 0 at the back face
    dR = round_isect(dWF, dZ, rb)                                 # rounded bottom edge (front/sides)
    c = rb * (2 - np.sqrt(2)); z0 = rb * (1 - 1 / np.sqrt(2))
    dC = np.maximum(np.maximum(dWF, dZ), (c + dWF + dZ) / np.sqrt(2))
    D1 = np.minimum(dR, np.maximum(dC, (Z3 - ZB) - z0))           # teardrop: 45-deg chamfer below tangent
    Dout = np.maximum(D1, dWB)                                    # back-bottom edge stays sharp (original)
    Dcav = np.maximum(D1 + T, round_isect(dWB + T, dZ + T, R_IN)) # cavity, with inner fillet at back/floor
    Dmid = 0.5 * (Dout + Dcav); HTL = 0.5 * (Dcav - Dout)
    gt = GTOP[None, :, k0:k1]
    gb = np.where(Y3 > 10, GBACK[:, None, k0:k1], -1e3)
    gf = np.where(Y3 < -40, GFRONT[:, None, k0:k1], -1e3)
    g = smax(smax(np.broadcast_to(gt, Dmid.shape), gb, K_BACK), gf, K_RIM)
    S = np.sqrt(Dmid ** 2 + np.maximum(g, 0) ** 2) - HTL          # shell with bullnose ends
    S = cut(S, X3, Y3, Z3)
    if S.min() > 0 or S.max() < 0:
        continue
    v, f, _, _ = marching_cubes(S.astype(np.float32), 0.0, spacing=(H, H, H))
    v += np.array([x[0], y[0], zz[0]])
    verts_all.append(v); faces_all.append(f + nv); nv += len(v)
    print('slab', k0, len(f))

V = np.vstack(verts_all); F = np.vstack(faces_all)
m = trimesh.Trimesh(V, F, process=False)
m.merge_vertices(digits_vertex=5)
m.update_faces(m.nondegenerate_faces()); m.remove_unreferenced_vertices()
m.fix_normals()
print('raw faces', len(m.faces), 'watertight', m.is_watertight)
try:
    import fast_simplification
    v2, f2 = fast_simplification.simplify(m.vertices, m.faces, target_reduction=1 - 900000 / len(m.faces))
    m2 = trimesh.Trimesh(v2, f2, process=True); m2.fix_normals()
    if m2.is_watertight: m = m2
    print('decimated faces', len(m.faces), 'watertight', m.is_watertight)
except Exception as e:
    print('no decimation', e)
m.export(OUT)
print('extents', m.extents.round(2), 'bounds', m.bounds.round(2), 'volume cm3', round(m.volume / 1000, 1))
