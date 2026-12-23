# Vendored untuk Badan Internet Von dari ~/workspace/aliran-jiwa/ed25519_mini.py
# (implementasi Ed25519 murni Python dari RFC 8032, domain publik) agar
# runtime badan-internet mandiri tanpa dependensi paket 'cryptography'.
# Ed25519 murni Python untuk Aliran Jiwa v2.
# Ditulis dari RFC 8032 (domain publik). Dipilih agar perilaku identik di
# Linux dan Windows tanpa dependensi luar (stdlib tidak punya Ed25519).
# Kecepatan bukan tujuan (laju entri kami entri per jam); kejujuran batas:
# implementasi referensi ini tidak tahan analisis kanal samping, dan itu
# diterima untuk model ancaman rumah ini (kunci dipakai skrip lokal).
import hashlib

b = 256
q = 2**255 - 19
l = 2**252 + 27742317777372353535851937790883648493


def H(m):
    return hashlib.sha512(m).digest()


def expmod(b_, e, m):
    return pow(b_, e, m)


def inv(x):
    return pow(x, q - 2, q)


d = -121665 * inv(121666) % q
I = pow(2, (q - 1) // 4, q)


def xrecover(y):
    xx = (y * y - 1) * inv(d * y * y + 1)
    x = pow(xx, (q + 3) // 8, q)
    if (x * x - xx) % q != 0:
        x = (x * I) % q
    if x % 2 != 0:
        x = q - x
    return x


By = 4 * inv(5) % q
Bx = xrecover(By)
B = [Bx % q, By % q]


def edwards(P, Q):
    x1, y1 = P
    x2, y2 = Q
    denom = inv(1 + d * x1 * x2 * y1 * y2)
    x3 = (x1 * y2 + x2 * y1) * denom
    denom2 = inv(1 - d * x1 * x2 * y1 * y2)
    y3 = (y1 * y2 + x1 * x2) * denom2
    return [x3 % q, y3 % q]


def scalarmult(P, e):
    if e == 0:
        return [0, 1]
    Q = scalarmult(P, e // 2)
    Q = edwards(Q, Q)
    if e & 1:
        Q = edwards(Q, P)
    return Q


def encodeint(y):
    bits = [(y >> i) & 1 for i in range(b)]
    return bytes([sum([bits[i * 8 + j] << j for j in range(8)]) for i in range(b // 8)])


def encodepoint(P):
    x, y = P
    bits = [(y >> i) & 1 for i in range(b - 1)]
    bits.append(x & 1)
    return bytes([sum([bits[i * 8 + j] << j for j in range(8)]) for i in range(b // 8)])


def bit(h, i):
    return (h[i // 8] >> (i % 8)) & 1


def publickey(seed32):
    h = H(seed32)
    a = 2**(b - 2) + sum(2**i * bit(h, i) for i in range(3, b - 2))
    A = scalarmult(B, a)
    return encodepoint(A)


def Hint(m):
    h = H(m)
    return sum(2**i * bit(h, i) for i in range(2 * b))


def signature(m, seed32, pk):
    h = H(seed32)
    a = 2**(b - 2) + sum(2**i * bit(h, i) for i in range(3, b - 2))
    r = Hint(h[b // 8:b // 4] + m)
    R = scalarmult(B, r)
    S = (r + Hint(encodepoint(R) + pk + m) * a) % l
    return encodepoint(R) + encodeint(S)


def isoncurve(P):
    x, y = P
    return (-x * x + y * y - 1 - d * x * x * y * y) % q == 0


def decodeint(s):
    return sum(2**i * bit(s, i) for i in range(0, b))


def decodepoint(s):
    y = sum(2**i * bit(s, i) for i in range(0, b - 1))
    x = xrecover(y)
    if x & 1 != bit(s, b - 1):
        x = q - x
    P = [x, y]
    if not isoncurve(P):
        raise Exception("titik bukan di kurva")
    return P


def checkvalid(sig, m, pk):
    if len(sig) != b // 4:
        raise Exception("panjang tanda tangan salah")
    if len(pk) != b // 8:
        raise Exception("panjang kunci publik salah")
    R = decodepoint(sig[0:b // 8])
    A = decodepoint(pk)
    S = decodeint(sig[b // 8:b // 4])
    h = Hint(sig[0:b // 8] + pk + m)
    return scalarmult(B, S) == edwards(R, scalarmult(A, h))
