import secrets


def square_and_multiply(base, exponent, modulus):
    # let ciphertext and message be the base
    # let the public and private keys e and d be the exponent
    # let the shared n value of both keys be the modulus

    # Then:
    # ciphertext = message^e (mod n)
    # message = ciphertext^d (mod n)

    result = 1
    binary = bin(exponent)[2:]

    for bit in binary:
        result = (result ** 2) % modulus

        if bit == "1":
            result = (result * base) % modulus

    return result


def is_prime(n, k=40):
    # Uses Miller-Rabin Primality Test

    if n <= 1: return False
    if n <= 3: return True
    if n % 2 == 0: return False

    # Write n-1 as 2^r * d
    r, d = 0, n - 1
    while d % 2 == 0:
        r += 1
        d //= 2

    for _ in range(k):
        a = secrets.randbelow(n - 4) + 2
        x = square_and_multiply(a, d, n)
        if x == 1 or x == n - 1:
            continue
        for _ in range(r - 1):
            x = square_and_multiply(x, 2, n)
            if x == n - 1:
                break
        else:
            return False
    return True


def generate_large_prime(bits=1024):
    while True:
        # Generate a random odd number of the specified bit length
        p = secrets.randbits(bits) | (1 << (bits - 1)) | 1
        if is_prime(p):
            return p


def extended_gcd(a, b):
    if a == 0:
        return b, 0, 1
    gcd, x1, y1 = extended_gcd(b % a, a)
    x = y1 - (b // a) * x1
    y = x1
    return gcd, x, y


def generate_keypair(bits=2048):
    p = generate_large_prime(bits // 2)
    q = generate_large_prime(bits // 2)

    while p == q:
        q = generate_large_prime(bits // 2)

    n = p * q
    phi = (p - 1) * (q - 1)

    # Common public exponent, very large for high security
    e = 2 ** 32 + 1

    # Use extended_gcd to find d
    gcd, d, _ = extended_gcd(e, phi)
    if d < 0:
        d += phi

    return ((e, n), (d, n))