"""Versión visual en Python del algoritmo de los 4 colores (fourcolors.cpp).

Uso:
    python3 fourcolors_visual.py                         # interfaz gráfica
    python3 fourcolors_visual.py entrada.in colores.in   # GUI con archivos
    python3 fourcolors_visual.py --consola [entrada] [colores]
"""

import argparse
import math
import os
import random
import shutil
import sys
import tempfile

DEFAULT_ENTRADA = "entrada.in"
DEFAULT_COLORES = "colores.in"
COLORES_DEFECTO = ["Rojo", "Azul", "Verde", "Amarillo"]

PALETA = {
    "rojo": "#e74c3c",
    "azul": "#3498db",
    "verde": "#2ecc71",
    "amarillo": "#f1c40f",
    "naranja": "#e67e22",
    "morado": "#9b59b6",
    "rosa": "#ff79c6",
    "cian": "#1abc9c",
    "gris": "#95a5a6",
    "cafe": "#8d6e63",
    "café": "#8d6e63",
    "negro": "#34495e",
    "blanco": "#ecf0f1",
}
PALETA_EXTRA = ["#e74c3c", "#3498db", "#2ecc71", "#f1c40f", "#e67e22", "#9b59b6", "#1abc9c", "#ff79c6"]

EJEMPLO = {
    1: [2, 3, 4, 5, 6],
    2: [1, 3, 6, 7],
    3: [1, 2, 4, 7, 8],
    4: [1, 3, 5, 8, 9],
    5: [1, 4, 6, 9, 10],
    6: [1, 2, 5, 7, 10],
    7: [2, 3, 6, 8, 10, 11],
    8: [3, 4, 7, 9, 11],
    9: [4, 5, 8, 10, 11],
    10: [5, 6, 7, 9, 11],
    11: [7, 8, 9, 10],
}


# --------------------------------------------------------------------------
# Lectura / escritura de archivos (mismo formato que fourcolors.cpp)
# --------------------------------------------------------------------------

def parse_entrada(texto):
    """Cada registro: `nodo vecino1 vecino2 ... |` (puede ocupar varias líneas o
    compartir línea con otros, como en fourcolors.cpp). Devuelve {nodo: [vecinos]}."""
    grafo = {}
    for registro in texto.split("|"):
        numeros = [int(t) for t in registro.split()]
        if not numeros:
            continue
        nodo, vecinos = numeros[0], numeros[1:]
        grafo.setdefault(nodo, [])
        for v in vecinos:
            if v != nodo and v not in grafo[nodo]:
                grafo[nodo].append(v)
    return simetrizar(grafo)


def parse_colores(texto):
    return [c.strip() for c in texto.split() if c.strip()]


def serializar_entrada(grafo):
    lineas = []
    for nodo in sorted(grafo):
        partes = [str(nodo)] + [str(v) for v in sorted(grafo[nodo])]
        lineas.append(" ".join(partes) + " |")
    return "\n".join(lineas) + "\n"


def guardar_atomico(ruta, texto):
    """Escribe en un temporal único del mismo directorio y lo renombra, para no dejar
    `ruta` a medias si falla. Sigue enlaces simbólicos y conserva los permisos."""
    destino = os.path.realpath(ruta)
    fd, temporal = tempfile.mkstemp(prefix=".fourcolors-", dir=os.path.dirname(destino))
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            f.write(texto)
            f.flush()
            os.fsync(f.fileno())
        if os.path.exists(destino):
            shutil.copymode(destino, temporal)
        else:
            os.chmod(temporal, 0o666 & ~_umask())
        os.replace(temporal, destino)
    except BaseException:
        if os.path.exists(temporal):
            os.remove(temporal)
        raise


def _umask():
    actual = os.umask(0)
    os.umask(actual)
    return actual


def simetrizar(grafo):
    resultado = {n: list(vs) for n, vs in grafo.items()}
    for nodo, vecinos in grafo.items():
        for v in vecinos:
            resultado.setdefault(v, [])
            if nodo not in resultado[v]:
                resultado[v].append(nodo)
    return resultado


# --------------------------------------------------------------------------
# Algoritmos. Emiten eventos (tipo, nodo, color, detalle) para animarlos.
# --------------------------------------------------------------------------

def colorear_voraz(grafo, colores):
    """Mismo algoritmo que fourcolors.cpp: recorre los nodos en orden y asigna
    el primer color no usado por sus vecinos."""
    asignacion = {}
    for nodo in sorted(grafo):
        usados = {asignacion[v] for v in grafo[nodo] if v in asignacion}
        yield ("visitar", nodo, None, sorted(usados, key=colores.index))
        disponibles = [c for c in colores if c not in usados]
        if not disponibles:
            yield ("fallo", nodo, None, "sin colores disponibles")
            return
        asignacion[nodo] = disponibles[0]
        yield ("asignar", nodo, disponibles[0], disponibles)


def colorear_backtracking(grafo, colores):
    """Backtracking iterativo: si un nodo se queda sin colores, deshace y prueba otro."""
    orden = sorted(grafo, key=lambda n: (-len(grafo[n]), n))
    siguiente = [0] * len(orden)
    asignacion = {}
    i, visitar = 0, True
    while 0 <= i < len(orden):
        nodo = orden[i]
        usados = {asignacion[v] for v in grafo[nodo] if v in asignacion}
        if visitar:
            yield ("visitar", nodo, None, sorted(usados, key=colores.index))
            visitar = False
        if nodo in asignacion:
            del asignacion[nodo]
            yield ("quitar", nodo, None, None)
        while siguiente[i] < len(colores) and colores[siguiente[i]] in usados:
            siguiente[i] += 1
        if siguiente[i] < len(colores):
            color = colores[siguiente[i]]
            siguiente[i] += 1
            asignacion[nodo] = color
            yield ("asignar", nodo, color, None)
            i, visitar = i + 1, True
        else:
            siguiente[i] = 0
            i -= 1
    if i < 0:
        yield ("fallo", None, None, "el grafo no se puede colorear con estos colores")


ALGORITMOS = {
    "Voraz (original C++)": colorear_voraz,
    "Backtracking": colorear_backtracking,
}


def ejecutar(algoritmo, grafo, colores):
    """Ejecuta un algoritmo completo. Devuelve (asignacion, exito)."""
    asignacion = {}
    for tipo, nodo, color, _ in algoritmo(grafo, colores):
        if tipo == "asignar":
            asignacion[nodo] = color
        elif tipo == "quitar":
            asignacion.pop(nodo, None)
        elif tipo == "fallo":
            return asignacion, False
    return asignacion, True


def es_valida(grafo, asignacion):
    return all(
        nodo in asignacion and asignacion[nodo] != asignacion.get(v)
        for nodo, vecinos in grafo.items()
        for v in vecinos
    )


def color_hex(nombre, indice):
    return PALETA.get(nombre.lower(), PALETA_EXTRA[indice % len(PALETA_EXTRA)])


# --------------------------------------------------------------------------
# Interfaz gráfica
# --------------------------------------------------------------------------

def iniciar_gui(grafo, colores):
    import tkinter as tk
    from tkinter import filedialog, messagebox, ttk

    RADIO = 22
    FONDO = "#1e1e2e"
    SIN_COLOR = "#585b70"

    class App:
        def __init__(self, root):
            self.root = root
            root.title("Teorema de los 4 colores")
            root.configure(bg=FONDO)
            self.grafo = {}
            self.colores = list(colores)
            self.pos = {}
            self.asignacion = {}
            self.eventos = None
            self.animando = False
            self.actual = None
            self.seleccion = None
            self.arrastre = None

            panel = ttk.Frame(root, padding=10)
            panel.pack(side=tk.RIGHT, fill=tk.Y)
            self.canvas = tk.Canvas(root, width=760, height=600, bg=FONDO, highlightthickness=0)
            self.canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

            ttk.Label(panel, text="Algoritmo").pack(anchor="w")
            self.algoritmo = tk.StringVar(value=next(iter(ALGORITMOS)))
            ttk.Combobox(panel, textvariable=self.algoritmo, values=list(ALGORITMOS),
                         state="readonly", width=24).pack(fill=tk.X, pady=(0, 8))

            ttk.Button(panel, text="Colorear (animado)", command=self.animar).pack(fill=tk.X)
            ttk.Button(panel, text="Paso a paso", command=self.paso).pack(fill=tk.X, pady=2)
            ttk.Button(panel, text="Quitar colores", command=self.reiniciar).pack(fill=tk.X)

            ttk.Label(panel, text="Velocidad").pack(anchor="w", pady=(8, 0))
            self.velocidad = tk.Scale(panel, from_=1, to=10, orient=tk.HORIZONTAL, showvalue=False)
            self.velocidad.set(5)
            self.velocidad.pack(fill=tk.X)

            ttk.Label(panel, text="Modo de edición").pack(anchor="w", pady=(8, 0))
            self.modo = tk.StringVar(value="mover")
            for texto, valor in [("Mover nodos", "mover"), ("Agregar nodo", "agregar"),
                                 ("Conectar nodos", "conectar"), ("Eliminar", "eliminar")]:
                ttk.Radiobutton(panel, text=texto, variable=self.modo, value=valor,
                                command=self.cambiar_modo).pack(anchor="w")

            ttk.Separator(panel).pack(fill=tk.X, pady=8)
            ttk.Button(panel, text="Abrir entrada…", command=self.abrir).pack(fill=tk.X)
            ttk.Button(panel, text="Abrir colores…", command=self.abrir_colores).pack(fill=tk.X, pady=2)
            ttk.Button(panel, text="Guardar entrada…", command=self.guardar).pack(fill=tk.X)
            ttk.Button(panel, text="Grafo de ejemplo", command=lambda: self.cargar(EJEMPLO)).pack(fill=tk.X, pady=2)
            ttk.Button(panel, text="Grafo aleatorio", command=self.aleatorio).pack(fill=tk.X)
            ttk.Button(panel, text="Limpiar", command=lambda: self.cargar({})).pack(fill=tk.X, pady=2)

            ttk.Label(panel, text="Colores").pack(anchor="w", pady=(8, 0))
            self.leyenda = ttk.Frame(panel)
            self.leyenda.pack(fill=tk.X)

            ttk.Label(panel, text="Resultado").pack(anchor="w", pady=(8, 0))
            self.log = tk.Text(panel, width=30, height=12, state=tk.DISABLED, font=("Courier", 9))
            self.log.pack(fill=tk.BOTH, expand=True)

            self.estado = tk.StringVar()
            tk.Label(root, textvariable=self.estado, bg=FONDO, fg="#cdd6f4", anchor="w",
                     font=("Helvetica", 11)).place(x=10, y=8)

            self.canvas.bind("<Button-1>", self.click)
            self.canvas.bind("<B1-Motion>", self.mover)
            self.canvas.bind("<ButtonRelease-1>", lambda e: setattr(self, "arrastre", None))
            self.canvas.bind("<Configure>", self.redimensionar)
            self.tam = (760, 600)

            self.cargar(grafo)

        # ---------------- datos ----------------
        def cargar(self, grafo):
            self.detener()
            self.grafo = simetrizar(grafo)
            self.root.update_idletasks()
            self.tam = (max(self.canvas.winfo_width(), 200), max(self.canvas.winfo_height(), 200))
            self.pos = layout_resorte(self.grafo, *self.tam)
            self.reiniciar()

        def aleatorio(self):
            n = random.randint(8, 14)
            w, h = self.tam
            pts = {}
            for _ in range(2000):
                if len(pts) == n:
                    break
                p = (random.uniform(60, w - 60), random.uniform(80, h - 50))
                if all(math.dist(p, q) > 3 * RADIO for q in pts.values()):
                    pts[len(pts) + 1] = p
            grafo = {i: [] for i in pts}
            candidatos = sorted(
                ((a, b) for a in pts for b in pts if a < b),
                key=lambda ab: math.dist(pts[ab[0]], pts[ab[1]]),
            )
            aristas = []
            for a, b in candidatos:
                if not any(_se_cruzan(pts[a], pts[b], pts[c], pts[d]) for c, d in aristas
                           if len({a, b, c, d}) == 4):
                    aristas.append((a, b))
                    grafo[a].append(b)
            self.cargar(grafo)
            self.pos = pts
            self.dibujar()

        def abrir(self):
            ruta = filedialog.askopenfilename(filetypes=[("Entrada", "*.in"), ("Todos", "*")])
            if ruta:
                try:
                    with open(ruta, encoding="utf-8") as f:
                        self.cargar(parse_entrada(f.read()))
                except (OSError, ValueError) as e:
                    messagebox.showerror("Error", f"No se pudo leer el archivo:\n{e}")

        def abrir_colores(self):
            ruta = filedialog.askopenfilename(filetypes=[("Colores", "*.in"), ("Todos", "*")])
            if ruta:
                with open(ruta, encoding="utf-8") as f:
                    nuevos = parse_colores(f.read())
                if nuevos:
                    self.colores = nuevos
                    self.reiniciar()

        def guardar(self):
            ruta = filedialog.asksaveasfilename(defaultextension=".in", initialfile="entrada.in")
            if ruta:
                try:
                    guardar_atomico(ruta, serializar_entrada(self.grafo))
                except OSError as e:
                    messagebox.showerror("Error", f"No se pudo guardar el archivo:\n{e}")

        # ---------------- edición ----------------
        def redimensionar(self, e):
            sx, sy = e.width / self.tam[0], e.height / self.tam[1]
            self.pos = {n: (x * sx, y * sy) for n, (x, y) in self.pos.items()}
            self.tam = (e.width, e.height)
            self.dibujar()

        def nodo_en(self, x, y):
            for n, (nx, ny) in self.pos.items():
                if math.hypot(nx - x, ny - y) <= RADIO:
                    return n
            return None

        def arista_en(self, x, y):
            for a in self.grafo:
                for b in self.grafo[a]:
                    if a < b and _dist_segmento((x, y), self.pos[a], self.pos[b]) < 6:
                        return a, b
            return None

        def cambiar_modo(self):
            self.seleccion = None
            self.dibujar()

        def click(self, e):
            nodo = self.nodo_en(e.x, e.y)
            modo = self.modo.get()
            if modo == "mover":
                self.arrastre = nodo
                return
            if self.animando:
                return
            if modo == "agregar" and nodo is None:
                nuevo = max(self.grafo, default=0) + 1
                self.grafo[nuevo] = []
                self.pos[nuevo] = (e.x, e.y)
                self.reiniciar()
            elif modo == "conectar" and nodo is not None:
                if self.seleccion is None:
                    self.seleccion = nodo
                elif self.seleccion != nodo:
                    a, b = self.seleccion, nodo
                    if b in self.grafo[a]:
                        self.grafo[a].remove(b)
                        self.grafo[b].remove(a)
                    else:
                        self.grafo[a].append(b)
                        self.grafo[b].append(a)
                    self.seleccion = None
                    self.reiniciar()
                else:
                    self.seleccion = None
                self.dibujar()
            elif modo == "eliminar":
                if nodo is not None:
                    for v in self.grafo.pop(nodo):
                        self.grafo[v].remove(nodo)
                    del self.pos[nodo]
                    self.reiniciar()
                elif (arista := self.arista_en(e.x, e.y)) is not None:
                    a, b = arista
                    self.grafo[a].remove(b)
                    self.grafo[b].remove(a)
                    self.reiniciar()

        def mover(self, e):
            if self.modo.get() == "mover" and self.arrastre is not None:
                self.pos[self.arrastre] = (e.x, e.y)
                self.dibujar()

        # ---------------- algoritmo ----------------
        def detener(self):
            self.animando = False
            self.eventos = None
            self.actual = None

        def reiniciar(self):
            self.detener()
            self.asignacion = {}
            self.limpiar_log()
            self.estado.set(f"{len(self.grafo)} nodos · {sum(map(len, self.grafo.values())) // 2} aristas"
                            f" · {len(self.colores)} colores")
            self.dibujar()

        def paso(self):
            self.animando = False
            self.avanzar()

        def animar(self):
            if self.eventos is None and self.asignacion:
                self.reiniciar()
            self.animando = True
            self.tick()

        def tick(self):
            if not self.animando:
                return
            if self.avanzar():
                retardo = int(1100 / self.velocidad.get())
                self.root.after(retardo, self.tick)
            else:
                self.animando = False

        def avanzar(self):
            """Procesa un evento. Devuelve False cuando termina."""
            if self.eventos is None:
                if not self.grafo:
                    return False
                self.asignacion = {}
                self.limpiar_log()
                self.eventos = ALGORITMOS[self.algoritmo.get()](self.grafo, self.colores)
            try:
                tipo, nodo, color, detalle = next(self.eventos)
            except StopIteration:
                self.terminar()
                return False
            self.actual = nodo
            if tipo == "visitar":
                usados = ", ".join(detalle) or "ninguno"
                self.estado.set(f"Nodo {nodo}: vecinos usan {usados}")
            elif tipo == "asignar":
                self.asignacion[nodo] = color
                self.estado.set(f"Nodo {nodo} → {color}")
                self.escribir(f"nodo: {nodo} tiene color {color}")
            elif tipo == "quitar":
                self.asignacion.pop(nodo, None)
                self.estado.set(f"Retroceso: se quita el color del nodo {nodo}")
                self.escribir(f"  ↩ retroceso en nodo {nodo}")
            elif tipo == "fallo":
                self.dibujar()
                self.eventos = None
                self.animando = False
                msg = (f"Nodo {nodo}: {detalle}." if nodo is not None else f"{detalle.capitalize()}.")
                self.estado.set("✗ " + msg)
                self.escribir("✗ " + msg)
                if self.algoritmo.get() != "Backtracking":
                    messagebox.showwarning(
                        "Sin colores",
                        msg + "\n\nEl algoritmo voraz no siempre encuentra solución con 4 colores. "
                              "Prueba con \"Backtracking\".")
                return False
            self.dibujar()
            return True

        def terminar(self):
            self.eventos = None
            self.actual = None
            usados = len(set(self.asignacion.values()))
            ok = es_valida(self.grafo, self.asignacion)
            self.estado.set(("✓ Coloreado válido" if ok else "✗ Coloreado inválido") +
                            f" con {usados} color(es)")
            self.limpiar_log()
            for n in sorted(self.asignacion):
                self.escribir(f"nodo: {n} tiene color {self.asignacion[n]}")
            self.dibujar()

        # ---------------- dibujo ----------------
        def limpiar_log(self):
            self.log.configure(state=tk.NORMAL)
            self.log.delete("1.0", tk.END)
            self.log.configure(state=tk.DISABLED)

        def escribir(self, texto):
            self.log.configure(state=tk.NORMAL)
            self.log.insert(tk.END, texto + "\n")
            self.log.see(tk.END)
            self.log.configure(state=tk.DISABLED)

        def hex_de(self, color):
            return color_hex(color, self.colores.index(color)) if color in self.colores else SIN_COLOR

        def dibujar(self):
            c = self.canvas
            c.delete("all")
            for a in self.grafo:
                for b in self.grafo[a]:
                    if a < b and a in self.pos and b in self.pos:
                        conflicto = (a in self.asignacion and
                                     self.asignacion.get(a) == self.asignacion.get(b))
                        resaltada = self.actual in (a, b)
                        c.create_line(*self.pos[a], *self.pos[b],
                                      fill="#ff5555" if conflicto else ("#f5e0dc" if resaltada else "#6c7086"),
                                      width=3 if conflicto or resaltada else 2)
            for n, (x, y) in self.pos.items():
                relleno = self.hex_de(self.asignacion[n]) if n in self.asignacion else SIN_COLOR
                borde, grosor = "#11111b", 2
                if n == self.actual:
                    borde, grosor = "#ffffff", 4
                    c.create_oval(x - RADIO - 8, y - RADIO - 8, x + RADIO + 8, y + RADIO + 8,
                                  outline="#ffffff", dash=(4, 3))
                if n == self.seleccion:
                    borde, grosor = "#f9e2af", 4
                c.create_oval(x - RADIO, y - RADIO, x + RADIO, y + RADIO,
                              fill=relleno, outline=borde, width=grosor)
                c.create_text(x, y, text=str(n), fill="#11111b", font=("Helvetica", 12, "bold"))
            self.dibujar_leyenda()

        def dibujar_leyenda(self):
            for w in self.leyenda.winfo_children():
                w.destroy()
            conteo = {}
            for col in self.asignacion.values():
                conteo[col] = conteo.get(col, 0) + 1
            for col in self.colores:
                fila = ttk.Frame(self.leyenda)
                fila.pack(fill=tk.X)
                tk.Label(fila, bg=self.hex_de(col), width=2).pack(side=tk.LEFT, padx=(0, 6), pady=1)
                ttk.Label(fila, text=f"{col} ({conteo.get(col, 0)})").pack(side=tk.LEFT)

    root = tk.Tk()
    App(root)
    root.mainloop()


def layout_resorte(grafo, w, h, iteraciones=300, margen=50):
    """Distribución por fuerzas (Fruchterman-Reingold) partiendo de un círculo."""
    nodos = sorted(grafo)
    if not nodos:
        return {}
    cx, cy = w / 2, h / 2 + 15
    r = max(min(w, h) / 2 - margen - 20, 10)
    pos = {}
    for i, n in enumerate(nodos):
        ang = 2 * math.pi * i / len(nodos) - math.pi / 2
        pos[n] = [cx + r * math.cos(ang), cy + r * math.sin(ang)]
    k = math.sqrt((w - 2 * margen) * (h - 2 * margen) / len(nodos))
    temp = min(w, h) / 10
    for _ in range(iteraciones):
        desp = {n: [0.0, 0.0] for n in nodos}
        for i, a in enumerate(nodos):
            for b in nodos[i + 1:]:
                dx, dy = pos[a][0] - pos[b][0], pos[a][1] - pos[b][1]
                d = max(math.hypot(dx, dy), 0.01)
                f = k * k / d
                desp[a][0] += dx / d * f
                desp[a][1] += dy / d * f
                desp[b][0] -= dx / d * f
                desp[b][1] -= dy / d * f
        for a in nodos:
            for b in grafo[a]:
                if a < b:
                    dx, dy = pos[a][0] - pos[b][0], pos[a][1] - pos[b][1]
                    d = max(math.hypot(dx, dy), 0.01)
                    f = d * d / k
                    desp[a][0] -= dx / d * f
                    desp[a][1] -= dy / d * f
                    desp[b][0] += dx / d * f
                    desp[b][1] += dy / d * f
        for n in nodos:
            dx, dy = desp[n]
            d = max(math.hypot(dx, dy), 0.01)
            pos[n][0] = min(w - margen, max(margen, pos[n][0] + dx / d * min(d, temp)))
            pos[n][1] = min(h - margen, max(margen + 30, pos[n][1] + dy / d * min(d, temp)))
        temp *= 0.98
    return {n: tuple(p) for n, p in pos.items()}


def _orient(p, q, r):
    return (q[0] - p[0]) * (r[1] - p[1]) - (q[1] - p[1]) * (r[0] - p[0])


def _se_cruzan(p1, p2, p3, p4):
    d1, d2 = _orient(p3, p4, p1), _orient(p3, p4, p2)
    d3, d4 = _orient(p1, p2, p3), _orient(p1, p2, p4)
    return d1 * d2 < 0 and d3 * d4 < 0


def _dist_segmento(p, a, b):
    ax, ay = a
    bx, by = b
    dx, dy = bx - ax, by - ay
    largo = dx * dx + dy * dy
    t = 0 if largo == 0 else max(0, min(1, ((p[0] - ax) * dx + (p[1] - ay) * dy) / largo))
    return math.hypot(p[0] - (ax + t * dx), p[1] - (ay + t * dy))


# --------------------------------------------------------------------------

def leer(ruta, parser):
    with open(ruta, encoding="utf-8") as f:
        return parser(f.read())


def leer_o_defecto(ruta, ruta_defecto, parser, defecto, descripcion):
    """Si el usuario indicó `ruta`, debe existir. Si no, usa `ruta_defecto` o, si
    tampoco existe, `defecto` avisando por stderr."""
    if ruta is not None:
        return leer(ruta, parser)
    try:
        return leer(ruta_defecto, parser)
    except FileNotFoundError:
        print(f"Aviso: no se encontró {ruta_defecto}; se usa {descripcion}.", file=sys.stderr)
        return defecto


def main(argv=None):
    p = argparse.ArgumentParser(description="Teorema de los 4 colores (versión visual)")
    p.add_argument("entrada", nargs="?", help=f"archivo de grafo (por defecto {DEFAULT_ENTRADA})")
    p.add_argument("colores", nargs="?", help=f"archivo de colores (por defecto {DEFAULT_COLORES})")
    p.add_argument("--consola", action="store_true", help="imprime el resultado sin interfaz gráfica")
    p.add_argument("--backtracking", action="store_true", help="usa backtracking en modo consola")
    args = p.parse_args(argv)

    try:
        grafo = leer_o_defecto(args.entrada, DEFAULT_ENTRADA, parse_entrada, EJEMPLO, "el grafo de ejemplo")
        colores = leer_o_defecto(args.colores, DEFAULT_COLORES, parse_colores, COLORES_DEFECTO,
                                 "Rojo, Azul, Verde y Amarillo")
    except (OSError, ValueError) as e:
        print(f"Error al leer los archivos: {e}", file=sys.stderr)
        return 2
    if not colores:
        print("Error: el archivo de colores está vacío.", file=sys.stderr)
        return 2

    if args.consola:
        algoritmo = colorear_backtracking if args.backtracking else colorear_voraz
        asignacion, exito = ejecutar(algoritmo, grafo, colores)
        for n in sorted(asignacion):
            print(f"nodo: {n} tiene color {asignacion[n]}")
        if not exito:
            print("No fue posible colorear el grafo con los colores dados.", file=sys.stderr)
            return 1
        return 0

    iniciar_gui(grafo, colores)
    return 0


if __name__ == "__main__":
    sys.exit(main())
