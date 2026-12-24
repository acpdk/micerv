# Calibration texts

Each folder holds a finished short story, written for this repository, twice: `clean/` as it
is, and `planted/` with errors put in on purpose. `key.json` lists the errors. A reader that is
worth trusting finds the planted ones and invents few in the clean text.

```sh
micerv read start --reader <name> --text evals/calibration/es-01/planted
micerv read run r001 --command "<command that runs a model>"
micerv calibrate r001 evals/calibration/es-01/key.json
```

Never let the reader see `key.json`, the other version, or this folder's history. Results so
far are in [docs/calibration.md](../../docs/calibration.md).
