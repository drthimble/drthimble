# Example: everything on one Mac

*As of 23 December 2026, with Spine 2.1.0, Thalamus 2.1.0, llama.cpp 1.2.0, TEI 1.10.0 and
Hindsight 1.3.2. Models and options change quickly: newer ones may do better.*

One Mac can run every model Dr.Thimble uses, so your chats go to no model outside your own
computer. This is the maintainer's setup, on a **Mac mini M4 Pro with 64 GB of memory**. It is an
example, not a requirement: any OpenAI-compatible server will do, and a smaller model needs less
memory.

| For | Program | Model | Port | Memory |
|---|---|---|---|---|
| Spine's summaries, tags and wikis | [llama.cpp](https://github.com/ggml-org/llama.cpp) | [Qwen4-35B-A3B](https://huggingface.co/unsloth/Qwen4-35B-A3B-GGUF), `UD-IQ4_XS` | 8080 | about 30 GB |
| Thalamus' search by meaning | [Text Embeddings Inference](https://github.com/huggingface/text-embeddings-inference) (TEI) | [bge-m3](https://huggingface.co/BAAI/bge-m3) | 8081 | about 5 GB |
| Thalamus' ranking of the hits | llama.cpp | [bge-reranker-v2-m3](https://huggingface.co/gpustack/bge-reranker-v2-m3-GGUF), `Q8_0` | 8082 | under 1 GB |
| Memory banks (optional) | [Hindsight](https://github.com/hindsightai/hindsight) in a container | uses the three above | 8888 | 3 GB reserved |

Take it step by step: the LLM alone is all Spine needs for its wikis, and Colliculus asks the same
one for its questions (its first search over a long history takes a while:
[what it costs](https://github.com/drthimble/colliculus/blob/main/docs/how-it-works.md#what-it-costs)). The embedding server and the
reranker add Thalamus' search by meaning, Hindsight the memory banks.

## 1. The programs and a key

```bash
brew install llama.cpp text-embeddings-inference hf
mkdir -p ~/models && (umask 077; openssl rand -hex 24 > ~/models/api-key)
```

Both llama.cpp servers below ask for that key. Each server runs in a terminal window of its own.

## 2. The LLM

The model comes in two files. The second one, a large table, is replaced here by a more precise
version of it; llama.cpp reads it from the disk as needed. Together they take about 42 GB on disk.

```bash
hf download unsloth/Qwen4-35B-A3B-GGUF --local-dir ~/models/qwen4 \
  --include "UD-IQ4_XS/*-00001-of-00002.gguf" "engram/*Q8_0*"

llama-server --host 127.0.0.1 --port 8080 --api-key-file ~/models/api-key \
  --model ~/models/qwen4/UD-IQ4_XS/Qwen4-35B-A3B-UD-IQ4_XS-00001-of-00002.gguf \
  --ple ~/models/qwen4/engram/Qwen4-35B-A3B-engram-Q8_0.gguf_file \
  --alias local-llm --ctx-size 128000 --flash-attn on \
  --cache-type-k q8_0 --cache-type-v q8_0 \
  --spec-type draft-mtp --spec-draft-n-max 2 \
  --temp 1.0 --top-p 0.95 --top-k 20 --min-p 0.0 \
  --sleep-idle-seconds 600
```

- `--ctx-size 128000` leaves room for long chats: Spine sends up to 100,000 tokens per call and
  splits longer ones. With less memory, lower both (`max_input_tokens` in `[enrich]`).
- `--cache-type-k` and `--cache-type-v` make the context take about half the memory.
- `--sleep-idle-seconds 600` lets the model go after ten minutes without a call; the next call
  loads it again.

**In Spine**, on **Processing**, card **Language model**: address `http://127.0.0.1:8080/v1`,
model `local-llm`, and the key from `~/models/api-key`. This model thinks before it answers, which
takes long and brings little here; the card's **Check** finds the setting that turns it off. In
`spine.toml` it looks like this:

```toml
[enrich]
base_url     = "http://127.0.0.1:8080/v1"
model        = "local-llm"
tags         = "tags.txt"
language     = "en"
api_key_file = "secrets/llm.key"
extra_body   = { reasoning_effort = "none" }
temperature  = 0.7
top_p        = 0.8
presence_penalty = 1.5
```

## 3. Embedding server and reranker

```bash
text-embeddings-router --model-id BAAI/bge-m3 --dtype float16 --auto-truncate true \
  --hostname 127.0.0.1 --port 8081
```

```bash
llama-server --host 127.0.0.1 --port 8082 --api-key-file ~/models/api-key \
  --hf-repo gpustack/bge-reranker-v2-m3-GGUF:Q8_0 --alias bge-reranker-v2-m3 \
  --reranking --pooling rank \
  --ctx-size 16384 --parallel 8 --batch-size 2048 --ubatch-size 2048
```

A question and one text must fit into one `--ubatch-size`, or the reranker refuses the request.

**In Thalamus**, on **Sources**, part **Search & server**: fill in the cards for embedding and
reranking, then press **Check**. In `thalamus.toml`:

```toml
[semantic]
embed_url  = "http://127.0.0.1:8081/v1/embeddings"
rerank_url = "http://127.0.0.1:8082/v1/rerank"
rerank_token_file = "secrets/reranker_token"   # the key from ~/models/api-key
batch_size = 32
max_concurrent = 2

[search_all]
```

Leave `source_min_score` in `[search_all]` unset: llama.cpp's scores are not between 0 and 1.

## 4. Hindsight (optional)

Hindsight runs in a container, here with Apple's [container](https://github.com/apple/container);
its database is built in. It needs macOS 26 or later; Docker works much the same way.

A container cannot reach the Mac's `127.0.0.1`. Start the three servers above with the Mac's
address in your network instead (`ipconfig getifaddr en0`), and use that address in Spine and
Thalamus too. Your whole network can then reach them: the two llama.cpp servers ask for the key,
the embedding server does not. Do this only in a network you trust.

Write `~/models/hindsight.env` (`chmod 600`), with your address for `192.0.2.10`:

```bash
HINDSIGHT_API_LLM_PROVIDER=openai
HINDSIGHT_API_LLM_BASE_URL=http://192.0.2.10:8080/v1
HINDSIGHT_API_LLM_MODEL=local-llm
HINDSIGHT_API_LLM_API_KEY=<the key from ~/models/api-key>
HINDSIGHT_API_LLM_EXTRA_BODY={"reasoning_effort":"none"}
HINDSIGHT_API_LLM_MAX_CONCURRENT=1
HINDSIGHT_API_LLM_STRICT_SCHEMA=true
HINDSIGHT_API_EMBEDDINGS_PROVIDER=tei
HINDSIGHT_API_EMBEDDINGS_TEI_URL=http://192.0.2.10:8081
HINDSIGHT_API_RERANKER_PROVIDER=cohere
HINDSIGHT_API_RERANKER_COHERE_BASE_URL=http://192.0.2.10:8082/v1/rerank
HINDSIGHT_API_RERANKER_COHERE_API_KEY=<the key from ~/models/api-key>
HINDSIGHT_API_RERANKER_COHERE_MODEL=bge-reranker-v2-m3
HINDSIGHT_API_TENANT_EXTENSION=hindsight_api.extensions.builtin.tenant:ApiKeyTenantExtension
HINDSIGHT_API_TENANT_API_KEY=<a second key, for Spine and Thalamus>
```

`cohere` is only the name of the format: the requests go to your own reranker.

```bash
container system start
container volume create hindsight_data
container run --rm -u 0 --entrypoint sh --volume hindsight_data:/data \
  ghcr.io/vectorize-io/hindsight:latest-slim -c 'chown hindsight:hindsight /data'

container run --name hindsight --detach --cpus 2 --memory 3G \
  --publish 127.0.0.1:8888:8888 \
  --volume hindsight_data:/home/hindsight/.pg0/instances \
  --env-file ~/models/hindsight.env \
  ghcr.io/vectorize-io/hindsight:latest-slim
```

The volume keeps the memories when you replace the container. **In Spine**, add a Hindsight server
with the address `http://127.0.0.1:8888` and the second key, and a bank on it. Thalamus reads the
same connection when it includes Spine's `spine.toml`.

## How fast it is

It works with your whole chat history, it just takes its time. To give an idea, these are the times
for a small sample of twelve short chats, measured on 23 December 2026 with all servers running:

| | Time |
|---|---|
| The LLM reads | about 550 tokens per second |
| The LLM writes | about 55 tokens per second |
| Spine: summaries and tags of 12 chats | 55 seconds |
| Spine: writing the wiki, with one topic page | 26 seconds |
| Hindsight: taking in the same 12 chats | 2 minutes |
| Thalamus: embedding the resulting wiki (97 sections) | 23 seconds, once |
| Thalamus: one search by meaning | 0.2 to 0.7 seconds |
| Hindsight: `recall` / `reflect` | 1 second / half a minute |

Longer chats take longer: for one of 50,000 tokens, reading alone is about a minute and a half. So
let the first import of a few hundred chats run overnight. After that, Spine reads only new and
changed chats, and an update is quick.
