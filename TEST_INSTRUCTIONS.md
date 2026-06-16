# Test Manual e Checklist GPU per archex

Questo documento descrive i passi per verificare la correttezza del contesto generato da archex e per testare l'inferenza sulla GPU libera (P40).

## Prerequisiti

- Repository clonato e directory corrente impostata sulla root del progetto archex.
- Python 3.12+ installato.
- Variabili d'ambiente opzionali (vedi sotto) impostate secondo le proprie esigenze.
- Per il test GPU: BeeLLama server in esecuzione sulla P40 (CUDA1) e in ascolto sulla porta 8090 (o porta personalizzata tramite `LLAMA_SERVER_URL`).
- Un modello GGUF compatibile con llama.cpp/BeeLLama (es. Qwen3.6-35B) disponibile e il percorso specificato tramite `MODEL_PATH`.

## Passi di Verifica

### 1. Controllo della Struttura del Progetto

Verificare la presenza dei file essenziali:

- [ ] `scan_repo.py`
- [ ] `budget.py`
- [ ] `run_llama.sh`
- [ ] `README.md`
- [ ] `PROGRESS.md`
- [ ] `TASK.md`

### 2. Esecuzione dello Scanner su un Repository di Test

Scegliere un repository di test (può essere lo stesso archex o un altro piccolo progetto). Per evitare di includere path assoluti, usare un percorso relativo o una variabile d'ambiente.

```bash
# Esempio: utilizzare la directory corrente come repository di test
export REPO_PATH="."   # oppure impostare su un percorso relativo
```

Eseguire lo scanner:

```bash
python3 scan_repo.py "$REPO_PATH"
```

Controllare l'output:

- [ ] Il file `repo_graph.json` viene creato nella directory corrente.
- [ ] Il file JSON è valido e contiene una chiave `"files"` con un elenco di file.
- [ ] Ogni file entry contiene almeno i campi: `"imports"` (lista) e `"symbols"` (lista).

### 3. Esecuzione dell'Algoritmo di Token Budgeting

Impostare il budget totale di token (es. 4096) e eseguire lo script di budgeting.

```bash
export TOTAL_TOKEN_BUDGET=4096   # valore di esempio, può essere variato
python3 budget.py
```

Verificare l'output:

- [ ] Il file `budgeted_context.json` viene creato.
- [ ] Il JSON è valido e contiene il grafo originale con un campo aggiuntivo `"token_budget"` per ogni file.
- [ ] La somma di tutti i `"token_budget"` è minore o uguale a `TOTAL_TOKEN_BUDGET`.
- [ ] Ogni `"token_budget"` è un intero positivo (≥ 1).

### 4. Controllo di Coerenza del Contesto

Facoltativo: utilizzare uno script piccolo per verificare che i budget siano stati assegnati proporzionalmente ai pesi (simboli + import).

```bash
python3 -c "
import json
with open('budgeted_context.json') as f:
    data = json.load(f)
files = data.get('files', {})
total_budget = sum(info.get('token_budget', 0) for info in files.values())
print(f'Total token budget assigned: {total_budget}')
"
```

### 5. Test di Inferenza sulla GPU (P40) - Facoltativo

> Questo passo richiede un modello GGUF e il server BeeLLama in esecuzione. Se non si dispone di queste risorse, segnare il punto come *non applicabile* e passare al passo successivo.

#### 5.1 Avvio del Server BeeLLama (se non già in esecuzione)

Assicurarsi che il server BeeLLama sia in ascolto sulla GPU P40 (CUDA1). Il metodo di avvio dipende dall'installazione; consultare la documentazione di BeeLLama.

#### 5.2 Impostazione delle Variabili d'ambiente per il Test

```bash
export MODEL_PATH="/path/to/qwen3.6-35b.gguf"   # usare un percorso relativo o variabile d'ambiente
export CTX_SIZE=4096                            # o il valore dal budgeted_context.json
export LLAMA_SERVER_URL="http://localhost:8090/completion"  # adjust if needed
```

#### 5.3 Esecuzione dello Script di Inferenza

```bash
./run_llama.sh
```

Verificare l'output:

- [ ] Lo script non termina con errori di percorso o di connessione.
- [ ] Viene mostrato un anteprima del prompt generato dal contesto.
- [ ] Viene ricevuta una risposta dal server BeeLLama (JSON con campo `"content"` o simile).
- [ ] La risposta è pertinente al contesto fornito (non obbligatorio controllare il significato, solo che non sia vuoto o un messaggio di errore).

#### 5.4 Controllo delle Risorse GPU (facoltativo)

Durante l'inferenza, è possibile monitorare l'utilizzo della GPU P40 tramite `nvidia-smi` per confermare che il calcolo avvenga sulla GPU corretta.

```bash
nvidia-smi
```

- [ ] La colonna `GPU-Util` mostra attività sulla GPU 1 (P40) mentre lo script è in esecuzione.

### 6. Pulizia (facoltativo)

Dopo i test, è possibile rimuovere i file generati se non servono più:

```bash
rm -f repo_graph.json budgeted_context.json
```

## Checklist di Verifica Finale

Segnare ogni punto completato:

- [ ] Struttura del progetto verificata.
- [ ] Scanner eseguito correttamente e `repo_graph.json` generato.
- [ ] Algoritmo di token budgeting eseguito correttamente e `budgeted_context.json` generato.
- [ ] Somma dei token budget ≤ TOTAL_TOKEN_BUDGET e ogni budget ≥ 1.
- [ ] (Facoltativo) Test di inferenza sulla GPU P40 eseguito con successo.
- [ ] Nessun errore critico riscontrato durante i passi sopra.

## Note sui Path e sulla Privacy

- Questo documento evita di includere path assoluti del sistema locale. Tutti i riferimenti ai file sono relativi alla directory del progetto.
- Per configurazioni che richiedono path (es. modello GGUF), utilizzare variabili d'ambiente o path relativi.
- Non includere informazioni personali, API key o token in chiaro.

## Aggiornamento dello Stato di Avanzamento

Una volta completata questa fase, aggiornare il file `PROGRESS.md` nella radice del progetto aggiungendo la riga:

```
✅ Fase 5/6 — Test manuale e checklist GPU: completata (2026-06-16)
```
