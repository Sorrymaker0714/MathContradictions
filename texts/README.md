# Selected model responses

[components.json](components.json) contains 223 continuations, one shared fragment preceding two continuations, and 48 short passages used to construct the controlled inputs. Filter on `kind == "continuation"` to read only model responses.

The [manifest](../reconstruct/MANIFEST.csv) links each draw to its text by component key. For example, `out.01` is the first response. The other fields record the problem, experimental context, character count and SHA-256 digest.

To see a response with its question, prefix and supplied feedback, follow the [input reconstruction instructions](../reconstruct/README.md). The original ProcessBench files are separate.
