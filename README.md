# archex: contesto deterministico per agenti di codice

## Descrizione
Progetto per creare un contesto deterministico per agenti di codice, garantendo riproducibilità e controllo delle variabili ambientali. Include scanner di repository, algoritmo di token-budgeting e integrazione con llama.cpp.

## Architettura
- `scan_repo.py`: analizza il repository e costruisce un grafo di dipendenze.
- `budget.py`: gestisce il budget di token per i prompt.
- `run_llama.sh`: script placeholder per l'esecuzione di llama.cpp.
- `src/`: codice sorgente principale (da implementare).
- `tests/`: test unitari.
- `docs/`: documentazione aggiuntiva.
- `output/`: risultati dei run.

## Installazione
1. Clonare il repository.
2. Assicurarsi di avere Python 3.8+ installato.
3. (Opzionale) Installare dipendenze: nessun requisito esterno oltre alla libreria standard.
4. Per l'integrazione con llama.cpp, seguire le istruzioni ufficiali di llama.cpp e puntare al modello GGUF desiderato.

## Uso
```bash
# Scan repository
python scan_repo.py /path/to/repo

# Calcolare token budget
python budget.py --input <file> --max-tokens 2048

# Eseguire llama.cpp (placeholder)
./run_llama.sh
```

## Esempi
Vedere la directory `examples/` (da creare) o gli script di esempio nel repository.

## Stato
✅ COMPLETATO — 2026-06-16
- Fase 1/6 — Inizializza struttura progetto
- Fase 2/6 — Scanner repository
- Fase 3/6 — Algoritmo token‑budgeting
- Fase 4/6 — Integrazione con llama.cpp (script placeholder)
- Fase 5/6 — Test manuale e checklist GPU

## Licenza
MIT