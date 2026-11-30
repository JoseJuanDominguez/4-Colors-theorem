# 4-Colors-theorem
This algorithm states that an n-region graph can be coloured with only 4 colours provided that its adjacent regions do not have the same colour.

## Versión visual en Python

`fourcolors_visual.py` es una versión gráfica (Tkinter) del algoritmo de `fourcolors.cpp`. Lee los mismos archivos `entrada.in` y `colores.in` y anima el coloreado nodo por nodo.

Requisitos: Python 3.8+ con Tkinter (en Ubuntu/Debian: `sudo apt install python3-tk`). No usa dependencias externas.

```bash
python3 fourcolors_visual.py                          # abre la interfaz con entrada.in y colores.in
python3 fourcolors_visual.py otra.in colores.in       # usa otros archivos
python3 fourcolors_visual.py --consola                # misma salida que el programa en C++
python3 fourcolors_visual.py --consola --backtracking # usa backtracking en consola
```

Funciones de la interfaz:

- **Algoritmos**: "Voraz (original C++)", igual al programa original, y "Backtracking", que deshace asignaciones cuando un nodo se queda sin colores.
- **Animación**: botón "Colorear (animado)" o "Paso a paso", con control de velocidad. Se resalta el nodo actual y sus aristas.
- **Edición del grafo**: mover, agregar, conectar o eliminar nodos y aristas con el ratón.
- **Archivos**: abrir y guardar entradas en el mismo formato (`nodo vecino1 vecino2 ... |`); grafo de ejemplo y grafo plano aleatorio.

Pruebas: `python3 -m unittest discover -s tests`
