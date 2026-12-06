---
title: "Minisign 2: post-quantum SLH-DSA signatures for files"
date: 2026-12-06T18:00:00+03:00
weight: 22
description: "Technical note: Minisign 2 adds post-quantum SLH-DSA signatures (FIPS 205). Three commands to try it, real output, implementation versions and where I plan to use it."
---

**Lead:** Minisign signs files and verifies signatures. There are no algorithms or parameters to choose, public keys are short, and there are only three main commands. Version 2 adds post-quantum SLH-DSA signatures (FIPS 205, formerly SPHINCS+) and keeps the previous format. Below: what changed, how to try it and where I plan to use it.

Date: December 6, 2026. Versions checked against the repositories on December 6, 2026.

## Version 2 changes the signature algorithm and keeps the format

Minisign appeared in 2015 as a replacement for PGP for signing files: a tiny specification, a simple interface, short keys that are easy to copy. The first version signs with Ed25519. The second adds SLH-DSA, a conservative hash-based scheme that NIST standardized in FIPS 205. It uses the SLH-DSA-SHA2-128s parameter set. At the 128-bit level the public key takes the same 32 bytes as an Ed25519 key. The SLH-DSA signature itself is 7856 bytes, and in my run the signature file with comments came out at 10.6 KB.

A large enough quantum computer, if one is built, will break Ed25519. There is no known quantum algorithm against SLH-DSA.

Speed is the price as well. On my machine signing a file takes about 0.44 s and verification about 1 ms (AMD Ryzen 9 9950X). With a password on the key it takes about 1.5 s, and the rest of the time goes to decrypting the key. The author writes that for signing updates this difference is not noticeable.

The author considered FAEST: small keys and signatures, symmetric primitives only. He turned it down because NIST has not standardized it yet, and a signature format needs to stay stable for years.

The format of keys and signatures is the same, only the label changes: `minisign2`. Recommended file names: `minisign2.key`, `minisign2.pub` and `<file>.minisig2`. Ed25519 keys and signatures keep working, and the `-E` flag creates such a pair or selects it. Older versions, minisign 0.12 and earlier, do not verify SLH-DSA signatures. SLH-DSA signatures are randomized: two signatures of the same file differ.

A signature carries a trusted comment: a line of metadata that cannot be changed without the secret key. It holds a version, a date or a file name, and this protects against a rollback to an older version: the signature shows that the file is older than the one expected. In an SLH-DSA signature the trusted comment is covered by the signature itself, there is no separate line for it.

For containers and OCI images there is a separate tool, cosign (a Sigstore project): it signs images and stores the signatures in the registry next to the image. I keep Minisign for ordinary files.

## A key, a signature and a check take three commands

As of December 6, 2026, three implementations support minisign2: minisign 2.0.0 (released on December 5), Minizign 0.2.1 (Zig, 0.2.0 released on December 4, 0.2.1 on December 5) and go-minisign v0.3.0 (a Go library, December 5). Below are the commands of minisign 2.0.0, the output is real.

By default `minisign -G` puts the secret key into `~/.minisign/minisign2.key` and the public key into `minisign2.pub` in the current folder. I set both paths with the `-s` and `-p` flags. The key is a throwaway one, from a temporary folder.

```console
$ minisign -G -s minisign2.key -p minisign2.pub
Please enter a password to protect minisign2.key.

Password:
Password (one more time):
Deriving a key from the password in order to encrypt the secret key... done

The secret key was saved as minisign2.key - Keep it secret!
The public key was saved as minisign2.pub - That one can be public.

Files signed using this key pair can be verified with the following command:

minisign -Vm <file> -P U0zeHACORGiXO2JkIe0ucVY32HW7HWUpAmGImHBh7yEtuVmgc4Ct2tJ9

minisign 0.12 and earlier can't verify signatures made with this key pair.
```

Signing a file with a trusted comment:

```console
$ minisign -S -s minisign2.key -m file.txt -t "test file, minisign 2.0.0"
Password (minisign2.key):
Deriving a key from the password and decrypting the secret key... done
```

A file `file.txt.minisig2` appears. Verification:

```console
$ minisign -Vm file.txt -p minisign2.pub
Signature and comment signature verified
Trusted comment: test file, minisign 2.0.0
```

If even one byte of the file changes, verification fails with `Signature verification failed` and exit code 1. A signature file has three lines: the untrusted comment, the signature itself in base64 and the trusted comment. For scripts, `-Q` (prints only the trusted comment) and `-P` (public key as a string) are useful. By default the trusted comment holds a timestamp and a file name.

Minizign has the same short flags: `minizign -G -s minisign2.key -p minisign2.pub`, `minizign -S -s minisign2.key -m file.txt`, `minizign -V -p minisign2.pub -m file.txt`. The author calls Minizign the reference implementation, and new features appear in it first. go-minisign works only as a library.

## Where I plan to use it

1. Signing a git bundle that a coding agent hands over for review. The trusted comment holds the branch name and the commit id, and the review side checks the signature and the match with the expected values. This way the branch cannot be swapped on the way.
2. Signing release artifacts of public mess.systems projects. The public key lives in the repository and in the README, with the verification command next to it.

## Sources

- Frank Denis. Minisign 2 is here, December 4, 2026: https://00f.net/2026/12/04/minisign2/
- minisign 2.0.0: https://github.com/jedisct1/minisign/releases/tag/2.0.0
- Minizign 0.2.0 and 0.2.1: https://github.com/jedisct1/zig-minisign/releases
- go-minisign v0.3.0: https://github.com/jedisct1/go-minisign/releases/tag/v0.3.0
- Minisign documentation, SLH-DSA signature format: https://jedisct1.github.io/minisign/
- FIPS 205, Stateless Hash-Based Digital Signature Standard: https://csrc.nist.gov/pubs/fips/205/final
- cosign, signing containers: https://docs.sigstore.dev/cosign/signing/signing_with_containers/
