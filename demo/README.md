# Demo for the tours in the READMEs

The GIFs in the READMEs come from a demo instance of Spine, Thalamus and Colliculus: invented chats,
a demo user `demo`, nothing of a real person. `demo.sh` builds it, starts it, records the tours and
removes it again, so they can be made anew after every release.

What it needs:

- checkouts of Spine, Thalamus and Colliculus (next to this repository, or `SPINE`, `THALAMUS` and
  `COLLICULUS`), each with `uv sync` done (Spine's with `--extra app`);
- a Hindsight server and an OpenAI-compatible LLM (here llama.cpp, model `LocalLLaMAcpp`), as
  `HINDSIGHT_UPSTREAM` and `LLM_UPSTREAM` (`host:port`). `forward.py` puts each on
  `127.0.0.1`, so the pictures show no address of a network;
- their keys in `$DEMO_DIR/secrets/hindsight-token` and `$DEMO_DIR/secrets/llm-api-key`
  (`DEMO_DIR` is `/Users/Shared/drthimble-demo` unless set);
- Google Chrome, which `record.py` drives headless and light, and ffmpeg.

```bash
export HINDSIGHT_UPSTREAM=host:port LLM_UPSTREAM=host:port
demo/demo.sh setup      # chats, wikis, enrichment, banks demo and demo_summaries
demo/demo.sh start      # the apps; Thalamus' and Colliculus' part is made anew
demo/demo.sh record     # all tours, $DEMO_DIR/shots/*.gif; or one: record settings
demo/demo.sh copy       # the recorded tours into docs/ of the checkouts
demo/demo.sh clean      # stops everything and deletes $DEMO_DIR
```

| Tour | File | Shown in |
|---|---|---|
| `memory` | `spine-tour.gif` | Spine's and Dr.Thimble's README |
| `settings` | `spine-settings.gif` | Spine's README |
| `thalamus` | `thalamus-tour.gif` | Thalamus' README |
| `colliculus` | `colliculus-tour.gif` | Colliculus' README |

Colliculus' tour needs no Hindsight and no `setup`: `demo_questions.py` writes a small wiki of
invented chats, and Colliculus searches it with the language model of a `spine.toml` you name:
`SPINE_TOML=<path> demo.sh start colliculus`, then `demo.sh record colliculus`. Without a name,
`start` takes the demo's own `spine.toml`. The model's address and name go into the demo folder
only, and `record.py` stops if a page would show them. The questions are the model's own; if none
comes from the chat about the laptop, `record.py` stops: start it again. Its talk with an agent is
drawn, not recorded; the answer goes to the app through `/mcp`. It settles a question for real:
start it again before the next recording.

Each tour also comes as a page of still pictures, for those who want to look closer:
`docs/spine-tour.md` with `docs/images/spine-tour/`, and so on. The READMEs link their GIF to that
page. `demo.sh copy` puts the GIF, the pictures and the page into the checkouts; commit them
there together. The tokens the tours of Thalamus and Colliculus show are demo ones: they go with the
demo folder.

The banks `demo` and `demo_summaries` stay on the Hindsight server; delete them there when
they are no longer needed. `make_chats.py` holds the invented chats; they are dated back from
the day of the run, so the overview always shows recent ones. `pages/` holds pages
of a person (`author: Demo User`): the one in `home/` is a source of a topic page, the one in
`facts/` is contradicted by a chat, so Spine proposes an edit. That proposal comes from the LLM;
if it is missing, `record.py` stops there. The recording approves a chat and confirms that edit
for real: run `setup` again before the next one.
