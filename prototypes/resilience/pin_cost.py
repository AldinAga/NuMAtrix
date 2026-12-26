"""How long does it take to try every PIN if somebody steals the shop's local database?

    python pin_cost.py          (needs argon2-cffi)

One guess = one Argon2id computation, so the time for all PINs is a multiplication, not a full run.
"""
import hashlib
import hmac
import os
import time

from argon2.low_level import Type, hash_secret_raw

SETTINGS = [("OWASP minimum, 19 MiB, t=2", 19456, 2), ("stronger, 64 MiB, t=3", 65536, 3)]


def one(pin, salt, memory, passes):
    return hash_secret_raw(pin, salt, time_cost=passes, memory_cost=memory, parallelism=1, hash_len=32, type=Type.ID)


def span(seconds):
    for unit, size in (("days", 86400), ("hours", 3600), ("minutes", 60)):
        if seconds >= size:
            return f"{seconds / size:.1f} {unit}"
    return f"{seconds:.0f} seconds"


def main():
    salt = os.urandom(16)
    for name, memory, passes in SETTINGS:
        times = []
        for _ in range(15):
            start = time.perf_counter()
            one(b"123456", salt, memory, passes)
            times.append(time.perf_counter() - start)
        cost = sorted(times)[7]
        print(f"{name}: {cost * 1000:.0f} ms per guess (median of 15, one core)")
        for digits in (4, 6):
            print(f"  all {digits}-digit PINs: {span(cost * 10 ** digits)} on 1 core, {span(cost * 10 ** digits / 16)} on 16 cores")

    # Real search of a small space: the thief has salt and verifier, once without and once with a device key.
    memory, passes, pin = 19456, 2, b"0137"
    plain = one(pin, salt, memory, passes)
    device_key = os.urandom(32)  # would live in the TPM of the shop computer, not in the database
    keyed = hmac.digest(device_key, plain, hashlib.sha256)
    start = time.perf_counter()
    found = keyed_found = None
    for n in range(1000):
        guess = one(b"%04d" % n, salt, memory, passes)
        if guess == plain:
            found = n
        if guess == keyed:
            keyed_found = n
    print(f"search of PINs 0000 to 0999: {time.perf_counter() - start:.0f} s; "
          f"PIN found: {found is not None}. The same guesses against the value computed with a device key: "
          f"found: {keyed_found is not None} (expected by construction: the thief lacks the key)")


if __name__ == "__main__":
    main()
