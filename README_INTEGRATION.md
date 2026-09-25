# Integrazione con llama.cpp (esempio)

> Questa è documentazione di un esempio di setup, non verificata automaticamente: `run_llama.sh` non è coperto da GPU/hardware reali in CI (vedi TEST_INSTRUCTIONS.md e i test in `tests/test_run_llama.py`, che coprono solo la validazione degli argomenti). I riferimenti a GPU, server e modelli specifici sono solo esempi da adattare al proprio ambiente.

Questo documento descrive come utilizzare lo script `run_llama.sh` per caricare il contesto token‑budgeted generato da archex in llama.cpp, usando come esempio una GPU NVIDIA Tesla P40 tramite un backend HTTP-compatibile ("BeeLLama" nell'esempio).

## Prerequisiti

- **Modello GGUF**: scaricare e posizionare un modello quantizzato compatibile con llama.cpp (es. Qwen3.6-35B-A3B-IQ4_XS.gguf) in una directory accessibile.
- **BeeLLama server**: assicurarsi che il backend BeeLLama sia in esecuzione sulla P40, in ascolto sulla porta 8090 (vedi sezione *Avvio del server*).
- **Variabili d'ambiente**: impostare le variabili richieste dallo script (vedi sotto).

## Avvio del server BeeLLama sulla P40

Il backend BeeLLama è ottimizzato per le GPU Pascal (sm_61) come la Tesla P40. Avviarlo con:

```bash
# Esempio di avvio (adattare i path)
./bee-llama-server \
  -m ./models/qwen3.6-35b.gguf \
  -c 4096 \
  --host 0.0.0.0 \
  --port 8090 \
  --n-gpu-layers 35  # valore indicativo; dipende dal modello e dalla VRAM disponibile
```

- `-c 4096`: dimensione del contesto (deve corrispondere o essere maggiore del token budget utilizzato).
- `--n-gpu-layers`: numero di layer da offloadare sulla GPU. Regolare in base alla VRAM disponibile (24 GB sulla P40). Un valore troppo alto può causare OOM.
- Per ulteriori opzioni, consultare la documentazione di BeeLLama.

## Utilizzo di `run_llama.sh`

Lo script `run_llama.sh` legge il file `budgeted_context.json` (o quello specificato tramite `INPUT_JSON`), genera un prompt testuale riassuntivo e lo invia al modello llama.cpp tramite il client CLI o l'API HTTP di BeeLLama.

### Variabili d'ambiente

| Variabile | Descrizione | Default |
|-----------|-------------|---------|
| `MODEL_PATH` | Percorso assoluto o relativo al file GGUF del modello. **Obbligatorio**. | (nessuno) |
| `CTX_SIZE` | Dimensione del contesto per llama.cpp. Deve essere >= al token budget totale usato. | `4096` |
| `INPUT_JSON` | Percorso al file JSON di contesto token‑budgeted. | `budgeted_context.json` |
| `PROMPT` | Testo da prependere al contesto. | `"Context for code generation:"` |
| `LLAMA_SERVER_URL` | URL dell'endpoint BeeLLama `/completion`. | `http://localhost:8090/completion` |
| `LLAMA_CLI` | Percorso al client CLI di llama.cpp (se si vuole usare invece dell'API HTTP). | `./llama-cli` |

### Esempio di utilizzo

```bash
export MODEL_PATH="./models/qwen3.6-35b.gguf"
export CTX_SIZE=4096   # o superiore al totale del budget
./run_llama.sh
```

Lo script stamperà un'anteprima del prompt e poi mostrerà la risposta del modello.

## Riduzione dei token e ottimizzazione VRAM

- **Token budgeting**: il file `budgeted_context.json` contiene già un budget di token per ogni file, calcolato dallo script `budget.py`. Il totale del budget è controllato dalla variabile d'ambiente `TOTAL_TOKEN_BUDGET` (default 2048, sovrascrivibile).
- **Contesto llama.cpp**: impostare `CTX_SIZE` uguale o leggermente superiore al totale del budget per evitare sprechi di VRAM.
- **Offload GPU**: utilizzare `--n-gpu-layers` nel server BeeLLama per bilanciare carico tra GPU e CPU. Iniziare con un valore conservativo (es. 20) e aumentare finché non si verificano errori di memoria.
- **Quantizzazione**: utilizzare modelli quantizzati (IQ4_XS, Q5_K_M, ecc.) per ridurre ulteriormente l'uso di VRAM.

## Note sulla configurazione

- Tutte le configurazioni sono gestite tramite variabili d'ambiente (vedi tabella sopra), nessun path è hardcoded nello script.
- I valori di esempio (GPU P40, porta 8090, nome "BeeLLama") descrivono una possibile configurazione, non un requisito: `run_llama.sh` funziona con qualunque server compatibile con l'API `/completion` di llama.cpp o con il client CLI `llama-cli`.

## Troubleshooting

- **Server non raggiungibile**: verificare che il server BeeLLama sia in esecuzione e raggiungibile all'indirizzo specificato in `LLAMA_SERVER_URL`.
- **Out of memory**: ridurre `--n-gpu-layers` o `CTX_SIZE`, oppure utilizzare un modello più piccolo/quantizzato maggiormente.
- **Risposta vuota o strana**: controllare che il prompt sia stato generato correttamente (lo script stampa un'anteprima). Assicurarsi che il modello supporti il formato di prompt usato (plain text).

## Licenza

MIT – vedere il file `LICENSE` nella radice del progetto (se presente).