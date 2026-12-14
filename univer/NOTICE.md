# Sources and attribution

This demonstration was developed with Codex. Its new adapter, experiments, and documentation are separate from the upstream project. It does not claim endorsement, adoption, or authorship by the upstream maintainers or paper authors.

* The compact fixture and RRSw implementation come from [susan-zhu/univer, revision 098d795](https://github.com/susan-zhu/univer/tree/098d79572000b86010fe2a7b81494873641fe130/EAGLE-main), under its [EAGLE-main license notice](notices/UPSTREAM-LICENSE), copyright 2025 SafeAI Lab (SAIL). See the [Apache License, Version 2.0](https://www.apache.org/licenses/LICENSE-2.0). The frozen JSON contains numeric distributions generated with the synthetic fixture.
* The one-step verifier and its exhaustive checker come from [infinityscroll/speculative-decoding-counterexamples, revision 275a3bd](https://github.com/infinityscroll/speculative-decoding-counterexamples/tree/275a3bddfe2cf6afef37c1ecb4b107429a9ed585/verifier) under its [MIT license](notices/VERIFIER-LICENSE), copyright 2026 Jitendra Prajapati. The copyright notice identifies the published repository's license holder. It does not assign personal credit for AI-generated results.

The distribution includes both original notices verbatim. The source files listed in `fetch.py` are obtained separately. They are saved unmodified and checked before use. The loader executes the full exact verifier and selected definitions from the other three files in memory, with their required dependencies supplied explicitly. No upstream code is patched on disk.
