# CT2AJ - Cli Translate 2 Angular Json

Recibe el output de errores de traducción de `ng build`, extrae los IDs numéricos con su texto, deduplica entradas y genera un JSON listo para insertar en el archivo de traducciones de Angular.

## Comportamiento

1. **Normaliza** el input: colapsa los tags `[ERROR\n    ]` partidos en múltiples líneas en un solo `[ERROR]`.
2. **Extrae** pares `{ id: texto }` de cada línea `No translation found for`.
   - Los tags de interpolación de Angular (`{$START_TAG_STRONG}`, etc.) se preservan tal cual.
   - Los sufijos de label (ej: `- "label-paypal-secret"`) se descartan.
   - Si hay IDs duplicados, gana la **última** ocurrencia.
3. **Advierte** por stderr si alguna línea con `No translation found for` no pudo ser parseada.
4. **Imprime** el resultado como JSON con indentación de 2 espacios.

## Ejemplo

**Input:**
```
✘ [ERROR
    ] No translation found for "2934752752934188277" ("Asegúrate de estar en la sección de {$START_TAG_STRONG}Live credentials{$CLOSE_TAG_STRONG}.").

✘ [ERROR
    ] No translation found for "3698279973746095787" ("Copia el {$START_TAG_STRONG}Client ID{$CLOSE_TAG_STRONG} y pégalo en el campo correspondiente.").

✘ [ERROR
    ] No translation found for "463621128036426935" ("Secret" - "label-paypal-secret").
```

**Output:**
```json
{
  "2934752752934188277": "Asegúrate de estar en la sección de {$START_TAG_STRONG}Live credentials{$CLOSE_TAG_STRONG}.",
  "3698279973746095787": "Copia el {$START_TAG_STRONG}Client ID{$CLOSE_TAG_STRONG} y pégalo en el campo correspondiente.",
  "463621128036426935": "Secret"
}
```

## Modos de uso

```bash
# Pipe — pipeá el output de ng build directamente:
ng build 2>&1 | uv run main.py

# Archivo — pasá un log guardado:
uv run main.py errors.txt

# Interactivo — pegá el texto y presioná Ctrl+D cuando termines:
uv run main.py
```

## Stack

- Python 3.12 (forzado via `.python-version`)
- `uv` como gestor de paquetes y runtime (sin pip, sin venv manual)
- Sin dependencias externas
