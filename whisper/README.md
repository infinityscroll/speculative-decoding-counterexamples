# A three-draft counterexample from a public speech recording

Run `python3 verify.py` in this directory. No dependencies, network or model files are required. The binary data consists of 51,864 little-endian float32 target scores followed by 51,864 draft scores, including masked entries represented as negative infinity. The verifier checks SHA256 and integer results. The separate full-archive hash in certificate.json identifies the source of row 128.

These scores were extracted from Whisper small.en and tiny.en for the same audio and preceding target tokens. The clip is [LibriSpeech test-clean](https://openslr.org/12/) 4992-41797-0004. The model hashes, selected prefix and decoder settings appear in provenance.json. This example was chosen retrospectively from 240 predictions by screening numerical RRS results. The certificate applies to the frozen scores. It establishes no claim about prevalence, throughput or transcription quality.

The comparison uses the two sampling laws distinguished in [Hu et al. v2, pp. 3–4](https://arxiv.org/pdf/2502.18779v2#page=3). The sequential draft law and the law of three independent draws conditioned on being distinct have different achievable hit rates. The conclusion here does not contradict their revised Table 1.

## Why a single token is sufficient

Let H be the event that the final output belongs to the three proposed tokens. Fix a token h with target mass p[h]. Every coupling of the output and draft set has

    p[h] - Pr(h absent) <= Pr(H) <= 1 - p[h] + Pr(h present).

The first inequality counts hits for h alone. The second gives all other tokens credit for a hit. In successive sampling the chance of missing h at each draw conditional on missing it so far is at most 1 - q[h]. For a tighter bound, sum the first two non-h draws over the largest 64 other weights and handle a draw from the remaining tail by assuming the conditional probability of h never increases afterward. In conditional Poisson sampling the inclusion probability is w[h] e2 / (w[h] e2 + e3) for unnormalized weights w and elementary symmetric polynomials on the other tokens.

On speech row 128, the third token of 4992-41797-0004, take h = 391. The basic lower bound is above 93.38%. The refined one is above 97.48%. The CPS upper bound is below 92.01%. This is a claim about the saved model outputs at exactly T = 7/10. The selection of the strongest RRS case was retrospective.

All arithmetic in the certificate after reading the binary32 inputs is integer arithmetic with denominator 10^34. To bound exp(-x), the script encloses the alternating series for exp(-x/256) using degree 27 and degree 28, checks 0 <= x/256 <= 1, and rounds outward through eight squarings. The remaining products and quotients are rounded in the conservative direction. The integer numerators in certificate.json are authoritative. The decimal numbers under approx are rounded for display.


## Connection to the verifier

The [constructive verifier](../verifier/README.md) uses this same speech position as one of its examples. The checks differ in what they assume. This certificate starts with float32 scores and encloses the exponentials with integers. The [verifier replay](../verifier/REPLAY.md) starts with rounded binary64 probability weights and bounds the achievable one-step hit probability. The certificate here does not rely on the new verifier being correct.

The recording comes from [LibriSpeech](https://www.openslr.org/12/) by Panayotov, Chen, Povey and Khudanpur, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The package contains the derived score vectors, with no waveform or model weights. Codex developed this example and the checking code for Jitendra Prajapati's investigation of the two sampling laws. Independent review is welcome.
