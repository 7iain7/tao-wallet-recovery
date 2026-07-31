# If this tool helps you recover your wallet, please consider a tip
# TAO Address: 5HbqeAQyFsVSRvwg8vkP5teMGShk9KAtWx9vScPjfn6ZEuEL
# Contact: 7iain7@gmail.com
# Because the number of combinations is practically infinite,
# it is computationally only possible to calculate a maximum of two missing words in a realistic timeframe.
import hashlib
import time
from itertools import combinations
from multiprocessing import Pool, cpu_count

from mnemonic import Mnemonic
from bip_utils import Substrate, SubstrateBip39SeedGenerator, SubstrateCoins
from bip_utils.base58 import Base58Encoder

# ============================================================
# EDIT THESE
# ============================================================

# Your 22 known words, IN ORDER, single spaces. (You can leave gaps mentally;
# just list the 22 you have, in the order they appear.)
KNOWN_22_WORDS = "word1 word2 word2 ..word22"

# Your wallet address:
KNOWN_ADDRESS = "your public address"

SS58_FORMAT = 42  # Bittensor. Leave as is.


_mnemo = Mnemonic("english")
_WORDLIST = _mnemo.wordlist
_W2I = {w: i for i, w in enumerate(_WORDLIST)}


def _ss58(pubkey, fmt):
    body = bytes([fmt]) + pubkey
    chk = hashlib.blake2b(b"SS58PRE" + body, digest_size=64).digest()[:2]
    return Base58Encoder.Encode(body + chk)


def _addr(mnemonic_str, fmt):
    seed = SubstrateBip39SeedGenerator(mnemonic_str).Generate()
    pk = Substrate.FromSeed(seed, SubstrateCoins.POLKADOT).PublicKey().RawCompressed().ToBytes()
    if len(pk) == 33:
        pk = pk[1:]
    return _ss58(pk, fmt)


def _cksum_ok(idxs):
    b = 0
    for i in idxs:
        b = (b << 11) | i
    return hashlib.sha256((b >> 8).to_bytes(32, "big")).digest()[0] == (b & 0xFF)


# Globals populated in each worker via initializer (picklable, Windows-safe)
_KNOWN = None
_TARGET = None
_FMT = None


def _init(known_words, target, fmt):
    global _KNOWN, _TARGET, _FMT
    _KNOWN, _TARGET, _FMT = known_words, target, fmt


def _search_pair(pair):
    """Search one (pos_a, pos_b) blank-position hypothesis. Returns match tuple or None."""
    a, b = pair
    slots = [None] * 24
    ki = 0
    for p in range(24):
        if p != a and p != b:
            slots[p] = _W2I[_KNOWN[ki]]
            ki += 1
    for ia in range(2048):
        slots[a] = ia
        for ib in range(2048):
            slots[b] = ib
            if _cksum_ok(slots):
                phrase = " ".join(_WORDLIST[x] for x in slots)
                if _addr(phrase, _FMT) == _TARGET:
                    return (a, b, _WORDLIST[ia], _WORDLIST[ib], phrase)
    return None


def _ordered_pairs():
    """Most-likely blank positions first: last-two, then pairs touching the end."""
    all_pairs = list(combinations(range(24), 2))
    # score: prefer pairs closer to the end (higher position sum), last-two first
    all_pairs.sort(key=lambda p: (p != (22, 23), -(p[0] + p[1])))
    return all_pairs


def main():
    known = KNOWN_22_WORDS.strip().split()
    if len(known) != 22:
        print(f"ERROR: expected 22 words, found {len(known)}.")
        return
    bad = [w for w in known if w not in _W2I]
    if bad:
        print(f"ERROR: not valid BIP39 words: {bad}")
        return

    pairs = _ordered_pairs()
    ncores = cpu_count()
    print(f"Cores: {ncores}   Position-pairs to test: {len(pairs)}")
    print("Checking the most likely gaps (end of phrase) first...\n")

    t0 = time.time()
    done = 0
    with Pool(processes=ncores, initializer=_init,
              initargs=(known, KNOWN_ADDRESS, SS58_FORMAT)) as pool:
        for result in pool.imap_unordered(_search_pair, pairs):
            done += 1
            if result:
                a, b, wa, wb, phrase = result
                pool.terminate()
                print(f"\n{'='*55}\n  MATCH FOUND (after {done} position-pairs, "
                      f"{time.time()-t0:.0f}s)\n{'='*55}")
                print(f"  Missing word at position {a+1}: {wa}")
                print(f"  Missing word at position {b+1}: {wb}")
                print(f"\n  Full 24-word phrase:\n  {phrase}\n{'='*55}")
                return
            if done % 5 == 0 or done <= 3:
                el = time.time() - t0
                rate = el / done
                eta = rate * (len(pairs) - done) / 60
                print(f"  {done}/{len(pairs)} pairs checked | "
                      f"{el/60:.1f} min elapsed | ~{eta:.0f} min remaining")

    print("\nNo match across all 276 position-pairs. That means:")
    print("  - At least one of your 22 words is misspelled or is the wrong word,")
    print("    OR three+ words are missing, OR a passphrase was used.")
    print("  With a wrong/typo'd word, brute force can't help - re-check the 22.")


if __name__ == "__main__":
    main()
