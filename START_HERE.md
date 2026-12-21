# Codeversl rebuilt edition

This is a new reconstruction. Your private data stays on your own machine. Choose the Phase 5 ZIP for the finished project. Each earlier ZIP contains the work up to that milestone.

Extract into a new directory and open a terminal in the extracted Codeversl-main directory. To restore the original upload, including the untouched backup, legacy libraries and private memory, run this before starting the application.

```sh
python3 import_original.py /path/to/Codeversl-main.zip
```

Supply the original ZIP you uploaded, keeping the original file name or adjusting the path. The importer validates its exact SHA-256 digest, refuses conflicting files and never uploads data. Keep the resulting folder private. The Phase 1 report describes the full local layout. Phase 1 and 2 are development checkpoints. Later versions support starting with a blank profile.

The prior session's archives could not be recovered. The replacement builds and checksums are different.
