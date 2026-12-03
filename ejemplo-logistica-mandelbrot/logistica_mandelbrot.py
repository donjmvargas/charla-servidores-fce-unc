#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
De los conejos al conjunto de Mandelbrot
========================================
Versión para lanzar en el servidor de la FCE (dentro de tmux).

Hace lo mismo que el notebook "logistica_mandelbrot.ipynb", pero:
  * reparte el trabajo entre varios núcleos del servidor,
  * no muestra nada en pantalla: guarda todo en una carpeta de resultados,
  * va informando su avance, así se puede mirar al volver a la sesión.

CÓMO LANZARLO EN EL SERVIDOR
----------------------------
  1. Conectarse:                ssh usuario@servidor
  2. Crear una sesión de tmux:  tmux new -s logistica
  3. Lanzar el programa:        python3 logistica_mandelbrot.py --calidad alta
  4. Desengancharse:            Ctrl+b y luego d   (ya se puede cerrar la notebook)
  5. Volver más tarde:          ssh usuario@servidor
                                tmux attach -t logistica

OPCIONES
--------
  --calidad   baja | media | alta    (por defecto: media)
  --nucleos   cuántos núcleos usar   (por defecto: 8, para dejar lugar a otras personas)
  --salida    carpeta de resultados  (por defecto: resultados_logistica)

Para ver cuánto ayudan los núcleos, comparar los tiempos de:
  python3 logistica_mandelbrot.py --calidad media --nucleos 1
  python3 logistica_mandelbrot.py --calidad media --nucleos 8
(el detalle queda en resultados_logistica/tiempos.txt)

RESULTADOS (en la carpeta de salida)
------------------------------------
  01_series.png, 02_sensibilidad.png          convergencia, oscilación y caos
  03_bifurcacion_logistica.png                diagrama de bifurcación de los conejos
  04_mandelbrot_y_bifurcacion.png             la bifurcación alineada con Mandelbrot
  05_animacion.mp4                            recorrido de r en cuatro paneles
  06_vista_3d.png, 07_giro_3d.mp4             la bifurcación como tercer eje de Mandelbrot
  08_mandelbrot_elevado.png, 09_giro_elevado.mp4   el conjunto entero, elevado a la altura
                                              de sus valores a largo plazo
  tiempos.txt                                 cuánto tardó cada paso

Requiere: numpy y matplotlib. Para el video .mp4 hace falta ffmpeg;
si no está instalado, la animación se guarda como .gif.
"""

import argparse
import os
import shutil
import subprocess
import time
from concurrent.futures import ProcessPoolExecutor
from functools import partial

import numpy as np
import matplotlib
matplotlib.use("Agg")          # sin ventanas: dibuja directo a archivos
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap


# ----------------------------------------------------------------------
# Parámetros de cada nivel de calidad
# ----------------------------------------------------------------------
CALIDADES = {
    #          valores de r  puntos por r  pixeles Mandelbrot   iteraciones  cuadros  resolución
    "baja":  dict(n_r=1200,  n_guardar=200,  ancho_m=1000, alto_m=500,  iter_m=200,  cuadros=60,  dpi=80),
    "media": dict(n_r=4000,  n_guardar=400,  ancho_m=2600, alto_m=1300, iter_m=500,  cuadros=150, dpi=100),
    "alta":  dict(n_r=10000, n_guardar=1000, ancho_m=6600, alto_m=3200, iter_m=1500, cuadros=300, dpi=150),
}
# Mandelbrot elevado: grilla de c, iteraciones descartadas, iteraciones anotadas, cuadros del giro
CALIDADES_ELEVADO = {
    "baja":  dict(grilla=(320, 260),  n_trans=600,  n_guardar=24, cuadros=48),
    "media": dict(grilla=(640, 520),  n_trans=1200, n_guardar=32, cuadros=120),
    "alta":  dict(grilla=(1300, 1050), n_trans=2500, n_guardar=48, cuadros=240),
}
# Vista 3D: valores de c de la "cortina", años anotados por c, grilla del piso y cuadros del giro
CALIDADES_3D = {
    "baja":  dict(n_c=700,  n_puntos=60,  piso=(220, 100), cuadros=48),
    "media": dict(n_c=1500, n_puntos=120, piso=(340, 150), cuadros=120),
    "alta":  dict(n_c=3500, n_puntos=250, piso=(560, 250), cuadros=240),
}

# Colores (los mismos de la presentación)
TINTA, PAPEL, NARANJA, AZUL = "#12202F", "#F6F5F1", "#E8833A", "#2E86AB"
CMAP_DENSIDAD = LinearSegmentedColormap.from_list("densidad", [PAPEL, "#9DB4C4", TINTA])
CMAP_MANDEL = LinearSegmentedColormap.from_list("mandel", [PAPEL, "#9DC3D6", AZUL, NARANJA])
CMAP_MANDEL.set_bad(TINTA)     # los puntos del conjunto se pintan oscuros

# Rangos de los gráficos
R_MIN, R_MAX = 2.5, 4.0        # tasa de crecimiento de los conejos
C_MIN, C_MAX = -2.05, 0.55     # eje real del plano de Mandelbrot (cálculo)
C_VISTA = 0.30                 # hasta dónde se muestra junto a la bifurcación
Y_MANDEL = 1.15                # alto (parte imaginaria) del plano de Mandelbrot

# Valores de r donde cambia el comportamiento (para marcar en los gráficos)
HITOS = [
    (3.0, "r = 3\nperíodo 2"),
    (1 + np.sqrt(6), "r ≈ 3,449\nperíodo 4"),
    (3.569946, "r ≈ 3,570\ncomienza el caos"),
    (1 + np.sqrt(8), "r ≈ 3,828\nventana de período 3"),
]

PISO_3D = -2.05               # altura a la que se dibuja el plano de Mandelbrot en la vista 3D
N_TRANSITORIO = 1500           # iteraciones que se descartan antes de mirar el "largo plazo"


# ----------------------------------------------------------------------
# Matemática básica
# ----------------------------------------------------------------------
def serie_logistica(r, x0=0.2, n=60):
    """Los primeros n años de la población x (fracción del máximo posible)."""
    x = np.empty(n + 1)
    x[0] = x0
    for k in range(n):
        x[k + 1] = r * x[k] * (1 - x[k])
    return x


def c_desde_r(r):
    """El valor de c del plano de Mandelbrot que corresponde a la tasa r."""
    return r * (2 - r) / 4


def r_desde_c(c):
    """La inversa: la tasa r (mayor o igual a 1) que corresponde a c."""
    return 1 + np.sqrt(np.clip(1 - 4 * np.asarray(c, dtype=float), 0, None))


def periodo_atractor(r, tol=1e-6, p_max=64):
    """Cuántos valores distintos visita la población a largo plazo (None = caos)."""
    x = 0.2
    for _ in range(20000):
        x = r * x * (1 - x)
    obs = np.empty(512)
    for k in range(obs.size):
        x = r * x * (1 - x)
        obs[k] = x
    for p in range(1, p_max + 1):
        if np.max(np.abs(obs[p:] - obs[:-p])) < tol:
            return p
    return None


def describir(p):
    if p is None:
        return "caos: nunca se repite"
    if p == 1:
        return "converge a un valor fijo"
    if p == 2:
        return "oscila entre 2 valores"
    return f"ciclo de {p} valores"


def coma(numero, decimales=3):
    """Escribe un número con coma decimal."""
    return f"{numero:.{decimales}f}".replace(".", ",")


# ----------------------------------------------------------------------
# Trabajos que se reparten entre los núcleos
# ----------------------------------------------------------------------
def densidad_columnas(valores, vmin, vmax, alto):
    """Cuenta cuántas veces cae cada columna de 'valores' en cada fila de una grilla."""
    n = valores.shape[1]
    fila = np.clip(((valores - vmin) / (vmax - vmin) * alto).astype(int), 0, alto - 1)
    celda = fila * n + np.arange(n)[None, :]
    return np.bincount(celda.ravel(), minlength=alto * n).reshape(alto, n)


def trabajo_bifurcacion_r(r_trozo, n_guardar, alto):
    """Diagrama de bifurcación de la sucesión logística, para un trozo de valores de r."""
    x = np.full(r_trozo.shape, 0.2)
    for _ in range(N_TRANSITORIO):
        x = r_trozo * x * (1 - x)
    puntos = np.empty((n_guardar, r_trozo.size))
    for k in range(n_guardar):
        x = r_trozo * x * (1 - x)
        puntos[k] = x
    return densidad_columnas(puntos, 0.0, 1.0, alto)


def trabajo_bifurcacion_c(c_trozo, n_guardar, alto):
    """Lo mismo para z -> z² + c sobre el eje real (empezando en z = 0, como en Mandelbrot)."""
    z = np.zeros(c_trozo.shape)
    for _ in range(N_TRANSITORIO):
        z = z * z + c_trozo
    puntos = np.empty((n_guardar, c_trozo.size))
    for k in range(n_guardar):
        z = z * z + c_trozo
        puntos[k] = z
    return densidad_columnas(puntos, -2.0, 2.0, alto)


def trabajo_mandelbrot(y_trozo, x_valores, max_iter):
    """Conjunto de Mandelbrot para un trozo de filas. Devuelve NaN dentro del conjunto
    y, fuera, cuánto tardó cada punto en escapar (suavizado)."""
    c = (x_valores[None, :] + 1j * y_trozo[:, None]).ravel()
    resultado = np.full(c.size, np.nan)
    z = np.zeros_like(c)
    indice = np.arange(c.size)
    for k in range(max_iter):
        z = z * z + c
        escapa = (z.real ** 2 + z.imag ** 2) > 16.0
        if escapa.any():
            resultado[indice[escapa]] = k + 1 - np.log2(np.log(np.abs(z[escapa])))
            sigue = ~escapa
            z, c, indice = z[sigue], c[sigue], indice[sigue]
        if z.size == 0:
            break
    return resultado.reshape(y_trozo.size, x_valores.size)


def tono(densidad):
    """Convierte conteos en tonos de gris bien contrastados (para dibujar)."""
    v = np.log1p(densidad.astype(float))
    tope = np.percentile(v[v > 0], 80) if np.any(v > 0) else 1.0
    return np.clip(v / tope, 0, 1)


def en_paralelo(funcion, trozos, nucleos):
    """Aplica 'funcion' a cada trozo, repartiendo entre 'nucleos' procesos."""
    if nucleos == 1:
        return [funcion(t) for t in trozos]
    with ProcessPoolExecutor(max_workers=nucleos) as ejecutor:
        return list(ejecutor.map(funcion, trozos))


# ----------------------------------------------------------------------
# Figura de la animación (se usa en el script y en el notebook)
# ----------------------------------------------------------------------
def achicar(imagen, max_ancho=1600):
    """Reduce una imagen muy grande para dibujar los cuadros más rápido."""
    paso = max(1, int(np.ceil(imagen.shape[1] / max_ancho)))
    return imagen[::paso, ::paso]


def crear_figura_animacion(dens_r, dens_c, mandel):
    fig = plt.figure(figsize=(14, 7.875), facecolor=PAPEL)
    grilla = fig.add_gridspec(2, 2, width_ratios=[1, 1.25], hspace=0.38, wspace=0.16,
                              left=0.05, right=0.98, top=0.83, bottom=0.08)
    ax_serie = fig.add_subplot(grilla[0, 0])
    ax_bif = fig.add_subplot(grilla[1, 0])
    ax_mand = fig.add_subplot(grilla[0, 1])
    ax_bifc = fig.add_subplot(grilla[1, 1])
    for ax in (ax_serie, ax_bif, ax_mand, ax_bifc):
        ax.set_facecolor(PAPEL)

    # Población de conejos año a año
    linea, = ax_serie.plot([], [], "-o", color=AZUL, ms=3, lw=1.2)
    ax_serie.set_xlim(0, 50)
    ax_serie.set_ylim(0, 1)
    ax_serie.set_xlabel("año n")
    ax_serie.set_ylabel("población $x_n$")
    ax_serie.set_title("Conejos: $x_{n+1} = r\\,x_n(1-x_n)$", loc="left", fontsize=12)

    # Bifurcación en r
    ax_bif.imshow(tono(achicar(dens_r)), origin="lower", aspect="auto", cmap=CMAP_DENSIDAD,
                  extent=[R_MIN, R_MAX, 0, 1], interpolation="antialiased")
    linea_r = ax_bif.axvline(R_MIN, color=NARANJA, lw=2)
    ax_bif.set_xlabel("tasa de crecimiento r")
    ax_bif.set_ylabel("población a largo plazo")
    ax_bif.set_title("Bifurcación de la sucesión logística", loc="left", fontsize=12)

    # Mandelbrot
    ax_mand.imshow(np.sqrt(achicar(mandel)), origin="lower", aspect="auto", cmap=CMAP_MANDEL,
                   extent=[C_MIN, C_MAX, -Y_MANDEL, Y_MANDEL], interpolation="antialiased")
    ax_mand.set_xlim(C_MIN, C_VISTA)
    ax_mand.set_ylim(-0.75, 0.75)
    orbita_m, = ax_mand.plot([], [], "o", color=NARANJA, ms=7, mec=TINTA, mew=0.8)
    punto_c, = ax_mand.plot([], [], "o", color=PAPEL, ms=10, mec=NARANJA, mew=2.5)
    ax_mand.set_ylabel("parte imaginaria")
    ax_mand.set_title("Conjunto de Mandelbrot: $z_{n+1} = z_n^2 + c$", loc="left", fontsize=12)

    # Bifurcación en c, alineada con Mandelbrot
    ax_bifc.imshow(tono(achicar(dens_c)), origin="lower", aspect="auto", cmap=CMAP_DENSIDAD,
                   extent=[-2.0, 0.25, -2, 2], interpolation="antialiased")
    ax_bifc.set_xlim(C_MIN, C_VISTA)
    linea_c = ax_bifc.axvline(0, color=NARANJA, lw=2)
    orbita_c, = ax_bifc.plot([], [], "o", color=NARANJA, ms=6, mec=TINTA, mew=0.8)
    ax_bifc.set_xlabel("c (eje real)")
    ax_bifc.set_ylabel("$z$ a largo plazo")
    ax_bifc.set_title("La misma bifurcación, sobre el eje real de Mandelbrot", loc="left", fontsize=12)

    titulo = fig.text(0.05, 0.945, "", fontsize=17, color=TINTA, weight="bold")
    subtitulo = fig.text(0.05, 0.900, "", fontsize=13, color="#4A5568")

    return dict(fig=fig, linea=linea, linea_r=linea_r, punto_c=punto_c, orbita_m=orbita_m,
                linea_c=linea_c, orbita_c=orbita_c, titulo=titulo, subtitulo=subtitulo)


def actualizar_figura(art, r):
    c = c_desde_r(r)
    serie = serie_logistica(r, n=50)
    art["linea"].set_data(np.arange(serie.size), serie)
    art["linea_r"].set_xdata([r, r])
    art["linea_c"].set_xdata([c, c])
    art["punto_c"].set_data([c], [0])

    # Largo plazo: los mismos valores, vistos como población x y como z = r(1/2 - x)
    x = 0.2
    for _ in range(N_TRANSITORIO):
        x = r * x * (1 - x)
    largo = np.empty(64)
    for k in range(largo.size):
        x = r * x * (1 - x)
        largo[k] = x
    z = r * (0.5 - largo)
    art["orbita_m"].set_data(z, np.zeros_like(z))
    art["orbita_c"].set_data(np.full_like(z, c), z)

    p = periodo_atractor(r)
    art["titulo"].set_text(f"r = {coma(r)}   →   c = r(2 − r)/4 = {coma(c)}")
    art["subtitulo"].set_text(f"Población a largo plazo: {describir(p)}")
    return art


def cuadros_r(n):
    """Valores de r para la animación: más cuadros donde pasan más cosas (r > 3,4)."""
    lento = n // 4
    return np.concatenate([np.linspace(2.6, 3.4, lento, endpoint=False),
                           np.linspace(3.4, 4.0, n - lento)])


# Cada proceso que dibuja cuadros arma su propia figura una sola vez
_ART = None


def _iniciar_dibujante(dens_r, dens_c, mandel):
    global _ART
    _ART = crear_figura_animacion(dens_r, dens_c, mandel)


def trabajo_cuadros(lote, carpeta, dpi):
    for i, r in lote:
        actualizar_figura(_ART, r)
        _ART["fig"].savefig(os.path.join(carpeta, f"cuadro_{i:04d}.png"), dpi=dpi,
                            facecolor=PAPEL)
    return len(lote)


# ----------------------------------------------------------------------
# Vista 3D: la bifurcación como tercer eje del conjunto de Mandelbrot
# ----------------------------------------------------------------------
def datos_cortina(n_c, n_puntos):
    """Puntos (c, z) de la bifurcación sobre el eje real: la 'cortina' de la vista 3D."""
    c = np.linspace(-2.0, 0.25, n_c)
    z = np.zeros(n_c)
    for _ in range(N_TRANSITORIO):
        z = z * z + c
    cs, zs = np.empty((n_puntos, n_c)), np.empty((n_puntos, n_c))
    for k in range(n_puntos):
        z = z * z + c
        cs[k], zs[k] = c, z
    # donde la sucesión se repite hay muchos puntos iguales: se dibuja uno solo
    pares = np.unique(np.column_stack([np.round(cs.ravel(), 6), np.round(zs.ravel(), 3)]), axis=0)
    return pares[:, 0], pares[:, 1]


def piso_mandelbrot(mandel, nx, ny):
    """El conjunto de Mandelbrot como baldosas de colores para el plano de la vista 3D."""
    filas = np.linspace(0, mandel.shape[0] - 1, ny).astype(int)
    columnas = np.linspace(0, mandel.shape[1] - 1, nx).astype(int)
    m = np.sqrt(mandel[np.ix_(filas, columnas)])
    vmin, vmax = np.nanmin(m), np.nanmax(m)
    colores = CMAP_MANDEL(np.nan_to_num((m - vmin) / (vmax - vmin), nan=0.0))
    colores[np.isnan(m)] = matplotlib.colors.to_rgba(TINTA)
    X, Y = np.meshgrid(np.linspace(C_MIN, C_MAX, nx), np.linspace(-Y_MANDEL, Y_MANDEL, ny))
    return X, Y, colores


def crear_figura_3d(piso, cortina):
    X, Y, colores = piso
    cs, zs = cortina
    fig = plt.figure(figsize=(12, 8.5), facecolor=PAPEL)
    ax = fig.add_subplot(projection="3d", computed_zorder=False)
    ax.set_facecolor(PAPEL)
    for eje in (ax.xaxis, ax.yaxis, ax.zaxis):
        eje.set_pane_color(matplotlib.colors.to_rgba(PAPEL))
    # El conjunto de Mandelbrot hace de piso; la bifurcación se levanta sobre su eje real
    ax.plot_surface(X, Y, np.full_like(X, PISO_3D), facecolors=colores, rstride=1, cstride=1,
                    shade=False, linewidth=0, antialiased=False)
    ax.plot([-2, 0.25], [0, 0], [PISO_3D, PISO_3D], color=NARANJA, lw=2)
    for r_h, _ in HITOS:
        ax.plot([c_desde_r(r_h)] * 2, [0, 0], [PISO_3D, 2], color="#4A5568", lw=0.8, ls="--")
    ax.scatter(cs, np.zeros_like(cs), zs, s=1.2, c=NARANJA, alpha=0.7, depthshade=False,
               linewidths=0)
    ax.set_xlim(C_MIN, C_MAX)
    ax.set_ylim(-Y_MANDEL, Y_MANDEL)
    ax.set_zlim(PISO_3D, 2)
    ax.set_yticks([-1, 0, 1])
    ax.set_zticks([-2, -1, 0, 1, 2])
    ax.set_box_aspect((C_MAX - C_MIN, 2 * Y_MANDEL, 2.4))
    ax.set_xlabel("Re(c)")
    ax.set_ylabel("Im(c)")
    ax.set_zlabel("z a largo plazo")
    titulo = fig.text(0.04, 0.94, "", fontsize=16, color=TINTA, weight="bold")
    fig.text(0.04, 0.905, "Plano: conjunto de Mandelbrot · Cortina naranja: bifurcación de "
             "z → z² + c para c real", fontsize=12, color="#4A5568")
    return dict(fig=fig, ax=ax, titulo=titulo)


def mirar_3d(art, elev, azim):
    art["ax"].view_init(elev=elev, azim=azim)
    textos = art.get("textos", {"arriba": "Desde arriba: el conjunto de Mandelbrot",
                                "medio": "La bifurcación levanta un tercer eje sobre el eje real",
                                "costado": "De costado: el diagrama de bifurcación"})
    if elev >= 80:
        art["titulo"].set_text(textos["arriba"])
    elif elev <= 3:
        art["titulo"].set_text(textos["costado"])
    else:
        art["titulo"].set_text(textos["medio"])


def camino_camara(n):
    """Recorrido de la cámara: de arriba (Mandelbrot), un giro, y de costado (bifurcación)."""
    quieto = max(1, n // 12)
    resto = n - 2 * quieto
    a, b = resto * 2 // 5, resto * 3 // 10
    c = resto - a - b
    suave = lambda t: 0.5 - 0.5 * np.cos(np.pi * t)
    vistas = [(89.0, -90.0)] * quieto
    vistas += [(89 - 67 * t, -90.0) for t in suave(np.linspace(0, 1, a, endpoint=False))]
    vistas += [(22.0, -90 + 55 * np.sin(np.pi * t)) for t in np.linspace(0, 1, b, endpoint=False)]
    vistas += [(22 - 22 * t, -90.0) for t in suave(np.linspace(0, 1, c))]
    vistas += [(0.0, -90.0)] * quieto
    return vistas


_ART3D = None


def _iniciar_dibujante_3d(piso, cortina):
    global _ART3D
    _ART3D = crear_figura_3d(piso, cortina)


def trabajo_cuadros_3d(lote, carpeta, dpi):
    for i, (elev, azim) in lote:
        mirar_3d(_ART3D, elev, azim)
        _ART3D["fig"].savefig(os.path.join(carpeta, f"cuadro_{i:04d}.png"), dpi=dpi,
                              facecolor=PAPEL)
    return len(lote)


def armar_video(carpeta, n_cuadros, base):
    """Une los cuadros en un .mp4 (con ffmpeg) o, si no hay ffmpeg, en un .gif."""
    if shutil.which("ffmpeg"):
        destino = base + ".mp4"
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", "15",
                        "-i", os.path.join(carpeta, "cuadro_%04d.png"),
                        "-vf", "pad=ceil(iw/2)*2:ceil(ih/2)*2", "-c:v", "libx264",
                        "-preset", "veryfast", "-pix_fmt", "yuv420p", destino], check=True)
    else:
        from PIL import Image
        destino = base + ".gif"
        imagenes = [Image.open(os.path.join(carpeta, f"cuadro_{i:04d}.png"))
                    for i in range(n_cuadros)]
        imagenes[0].save(destino, save_all=True, append_images=imagenes[1:], duration=67,
                         loop=0)
    return destino


def dibujar_en_paralelo(iniciar, datos, trabajo, tareas, carpeta, dpi, nucleos):
    """Reparte los cuadros entre los núcleos; cada proceso arma su figura una sola vez."""
    numerados = list(enumerate(tareas))
    if nucleos == 1:
        iniciar(*datos)
        trabajo(numerados, carpeta, dpi)
        return
    lotes = [numerados[i::nucleos] for i in range(nucleos)]
    with ProcessPoolExecutor(max_workers=nucleos, initializer=iniciar, initargs=datos) as ej:
        list(ej.map(partial(trabajo, carpeta=carpeta, dpi=dpi), lotes))


# ----------------------------------------------------------------------
# Mandelbrot elevado: cada punto del conjunto sube a la altura de sus valores a largo plazo
# ----------------------------------------------------------------------
def trabajo_mandelbrot_elevado(y_trozo, x_valores, n_trans, n_guardar, tol=1e-4):
    """Para los c del conjunto (en un trozo de filas), devuelve (Re c, Im c, Re z) de los
    valores del ciclo que recorre z a largo plazo: un punto por cada valor del ciclo.
    Los c cuyo ciclo todavía no se estabilizó (muy cerca del borde) se dejan afuera."""
    c = (x_valores[None, :] + 1j * y_trozo[:, None]).ravel()
    z = np.zeros_like(c)
    with np.errstate(over="ignore", invalid="ignore"):
        for k in range(n_trans):
            z = z * z + c
            if k % 10 == 9:                       # cada tanto se descartan los que escaparon
                quedan = (z.real ** 2 + z.imag ** 2) <= 4.0
                z, c = z[quedan], c[quedan]
        orbita = np.empty((n_guardar, c.size), dtype=complex)
        acotado = np.ones(c.size, dtype=bool)
        for k in range(n_guardar):
            z = z * z + c
            acotado &= (z.real ** 2 + z.imag ** 2) <= 4.0
            orbita[k] = z
    c, orbita = c[acotado], orbita[:, acotado]

    # Período del ciclo: el menor p tal que z se repite cada p pasos
    periodo = np.zeros(c.size, dtype=int)
    for p in range(1, n_guardar // 2 + 1):
        sin_asignar = periodo == 0
        if not sin_asignar.any():
            break
        dif = np.max(np.abs(orbita[p:, sin_asignar] - orbita[:-p, sin_asignar]), axis=0)
        periodo[np.flatnonzero(sin_asignar)[dif < tol]] = p

    filas = []
    for p in np.unique(periodo[periodo > 0]):
        cols = periodo == p
        n = cols.sum()
        filas.append(np.column_stack([np.repeat(c[cols].real, p), np.repeat(c[cols].imag, p),
                                      orbita[:p, cols].real.T.ravel()]))
    return np.vstack(filas) if filas else np.empty((0, 3))


def datos_elevado(grilla, n_trans, n_guardar, nucleos=1, max_puntos=1_500_000):
    nx, ny = grilla
    x_valores = np.linspace(C_MIN, C_MAX, nx)
    y_valores = np.linspace(-Y_MANDEL, Y_MANDEL, ny)
    trozos = np.array_split(y_valores, max(1, nucleos * 4))
    partes = en_paralelo(partial(trabajo_mandelbrot_elevado, x_valores=x_valores,
                                 n_trans=n_trans, n_guardar=n_guardar), trozos, nucleos)
    puntos = np.vstack(partes)
    if len(puntos) > max_puntos:                  # demasiados puntos: se toma una muestra
        elegidos = np.random.default_rng(0).choice(len(puntos), max_puntos, replace=False)
        puntos = puntos[elegidos]
    return puntos[:, 0], puntos[:, 1], puntos[:, 2]


CMAP_ALTURA = LinearSegmentedColormap.from_list("altura", [TINTA, AZUL, "#5FA8CC"])


def crear_figura_elevada(elevado, piso, cortina):
    X, Y, colores = piso
    cr, ci, h = elevado
    cs, zs = cortina
    fig = plt.figure(figsize=(12, 8.5), facecolor=PAPEL)
    ax = fig.add_subplot(projection="3d", computed_zorder=False)
    ax.set_facecolor(PAPEL)
    for eje in (ax.xaxis, ax.yaxis, ax.zaxis):
        eje.set_pane_color(matplotlib.colors.to_rgba(PAPEL))
    # Piso: la "sombra" plana del conjunto, como referencia
    ax.plot_surface(X, Y, np.full_like(X, PISO_3D), facecolors=colores, rstride=1, cstride=1,
                    shade=False, linewidth=0, antialiased=False, alpha=0.5)
    # El conjunto elevado, coloreado según la altura
    ax.scatter(cr, ci, h, c=h, cmap=CMAP_ALTURA, vmin=-1.6, vmax=1.0, s=0.8, alpha=0.7,
               depthshade=False, linewidths=0)
    # Sobre el eje real: la bifurcación de siempre
    ax.scatter(cs, np.zeros_like(cs), zs, s=1.2, c=NARANJA, alpha=0.8, depthshade=False,
               linewidths=0)
    ax.set_xlim(C_MIN, C_MAX)
    ax.set_ylim(-Y_MANDEL, Y_MANDEL)
    ax.set_zlim(PISO_3D, 2)
    ax.set_yticks([-1, 0, 1])
    ax.set_zticks([-2, -1, 0, 1, 2])
    ax.set_box_aspect((C_MAX - C_MIN, 2 * Y_MANDEL, 2.4))
    ax.set_xlabel("Re(c)")
    ax.set_ylabel("Im(c)")
    ax.set_zlabel("altura: Re(z) a largo plazo")
    titulo = fig.text(0.04, 0.94, "", fontsize=16, color=TINTA, weight="bold")
    fig.text(0.04, 0.905, "Cada punto del conjunto sube a la altura de los valores que visita z · "
             "En naranja, sobre el eje real: la bifurcación", fontsize=12, color="#4A5568")
    textos = {"arriba": "Desde arriba: el conjunto de Mandelbrot (el color indica la altura)",
              "medio": "El conjunto de Mandelbrot, elevado: una lámina por cada valor del ciclo",
              "costado": "De costado: la bifurcación aparece como el perfil de las láminas"}
    return dict(fig=fig, ax=ax, titulo=titulo, textos=textos)


_ARTELEV = None


def _iniciar_dibujante_elevado(elevado, piso, cortina):
    global _ARTELEV
    _ARTELEV = crear_figura_elevada(elevado, piso, cortina)


def trabajo_cuadros_elevado(lote, carpeta, dpi):
    for i, (elev, azim) in lote:
        mirar_3d(_ARTELEV, elev, azim)
        _ARTELEV["fig"].savefig(os.path.join(carpeta, f"cuadro_{i:04d}.png"), dpi=dpi,
                                facecolor=PAPEL)
    return len(lote)


# ----------------------------------------------------------------------
# Programa principal
# ----------------------------------------------------------------------
def main():
    opciones = argparse.ArgumentParser(description="Sucesión logística y conjunto de Mandelbrot")
    opciones.add_argument("--calidad", choices=CALIDADES, default="media")
    opciones.add_argument("--nucleos", type=int, default=min(8, os.cpu_count() or 1))
    opciones.add_argument("--salida", default="resultados_logistica")
    args = opciones.parse_args()

    q = CALIDADES[args.calidad]
    nucleos = max(1, args.nucleos)
    os.makedirs(args.salida, exist_ok=True)
    tiempos = []
    inicio_total = time.time()

    def avisar(texto):
        print(time.strftime("[%H:%M:%S] ") + texto, flush=True)

    def cronometrar(nombre, inicio):
        segundos = time.time() - inicio
        tiempos.append((nombre, segundos))
        avisar(f"   listo en {segundos:.1f} s")

    avisar(f"Calidad: {args.calidad} · núcleos: {nucleos} · resultados en: {args.salida}/")

    # 1. Series de tiempo -------------------------------------------------
    avisar("1/7  Series de la población de conejos")
    t = time.time()
    fig, ejes = plt.subplots(2, 2, figsize=(12, 7), sharey=True, facecolor=PAPEL)
    for ax, r in zip(ejes.ravel(), [2.8, 3.2, 3.5, 3.9]):
        ax.set_facecolor(PAPEL)
        ax.plot(serie_logistica(r), "-o", color=AZUL, ms=3, lw=1.2)
        ax.set_title(f"r = {coma(r, 1)}: {describir(periodo_atractor(r))}", loc="left")
        ax.set_ylim(0, 1)
        ax.set_xlabel("año n")
    ejes[0, 0].set_ylabel("población $x_n$")
    ejes[1, 0].set_ylabel("población $x_n$")
    fig.tight_layout()
    fig.savefig(os.path.join(args.salida, "01_series.png"), dpi=q["dpi"], facecolor=PAPEL)
    plt.close(fig)

    fig, ax = plt.subplots(figsize=(12, 4.5), facecolor=PAPEL)
    ax.set_facecolor(PAPEL)
    ax.plot(serie_logistica(3.9, x0=0.2), "-o", color=AZUL, ms=3, lw=1.2, label="empieza en 0,2")
    ax.plot(serie_logistica(3.9, x0=0.2000001), "-o", color=NARANJA, ms=3, lw=1.2,
            label="empieza en 0,2000001")
    ax.set_title("Caos (r = 3,9): una diferencia mínima al comienzo termina en trayectorias distintas",
                 loc="left")
    ax.set_xlabel("año n")
    ax.set_ylabel("población $x_n$")
    ax.legend(loc="lower left")
    fig.tight_layout()
    fig.savefig(os.path.join(args.salida, "02_sensibilidad.png"), dpi=q["dpi"], facecolor=PAPEL)
    plt.close(fig)
    cronometrar("Series", t)

    # 2. Bifurcación en r -------------------------------------------------
    avisar(f"2/7  Diagrama de bifurcación ({q['n_r']} valores de r)")
    t = time.time()
    alto_bif = q["n_r"] // 2
    r_valores = np.linspace(R_MIN, R_MAX, q["n_r"])
    trozos = np.array_split(r_valores, nucleos * 4)
    partes = en_paralelo(partial(trabajo_bifurcacion_r, n_guardar=q["n_guardar"], alto=alto_bif),
                         trozos, nucleos)
    dens_r = np.hstack(partes)

    fig, ax = plt.subplots(figsize=(12, 6.5), facecolor=PAPEL)
    ax.imshow(tono(dens_r), origin="lower", aspect="auto", cmap=CMAP_DENSIDAD,
              extent=[R_MIN, R_MAX, 0, 1], interpolation="antialiased")
    for i, (r_h, etiqueta) in enumerate(HITOS):
        ax.axvline(r_h, color=NARANJA, lw=1, ls="--")
        ax.text(r_h, 1.01 + 0.09 * (i % 2), etiqueta.replace("\n", " · "), ha="center",
                va="bottom", fontsize=9, color=TINTA)
    ax.set_xlabel("tasa de crecimiento r")
    ax.set_ylabel("población a largo plazo")
    ax.set_title("Diagrama de bifurcación de la sucesión logística", loc="left", pad=40)
    fig.tight_layout()
    fig.savefig(os.path.join(args.salida, "03_bifurcacion_logistica.png"), dpi=q["dpi"],
                facecolor=PAPEL)
    plt.close(fig)
    cronometrar("Bifurcación en r", t)

    # 3. Mandelbrot -------------------------------------------------------
    avisar(f"3/7  Conjunto de Mandelbrot ({q['ancho_m']} × {q['alto_m']} puntos, "
           f"hasta {q['iter_m']} iteraciones)")
    t = time.time()
    x_valores = np.linspace(C_MIN, C_MAX, q["ancho_m"])
    y_valores = np.linspace(-Y_MANDEL, Y_MANDEL, q["alto_m"])
    trozos = np.array_split(y_valores, nucleos * 4)
    mandel = np.vstack(en_paralelo(partial(trabajo_mandelbrot, x_valores=x_valores,
                                           max_iter=q["iter_m"]), trozos, nucleos))
    cronometrar("Mandelbrot", t)

    # 4. Bifurcación en c y figura conjunta ------------------------------
    avisar("4/7  Bifurcación sobre el eje real de Mandelbrot")
    t = time.time()
    c_valores = np.linspace(-2.0, 0.25, q["n_r"])
    trozos = np.array_split(c_valores, nucleos * 4)
    dens_c = np.hstack(en_paralelo(partial(trabajo_bifurcacion_c, n_guardar=q["n_guardar"],
                                           alto=alto_bif), trozos, nucleos))

    fig, (ax_m, ax_b) = plt.subplots(2, 1, figsize=(12, 10), sharex=True, facecolor=PAPEL,
                                     gridspec_kw=dict(height_ratios=[1.15, 1], hspace=0.08))
    ax_m.imshow(np.sqrt(mandel), origin="lower", aspect="auto", cmap=CMAP_MANDEL,
                extent=[C_MIN, C_MAX, -Y_MANDEL, Y_MANDEL], interpolation="antialiased")
    ax_m.set_ylim(-0.9, 0.9)
    ax_m.set_ylabel("parte imaginaria")
    ax_b.imshow(tono(dens_c), origin="lower", aspect="auto", cmap=CMAP_DENSIDAD,
                extent=[-2.0, 0.25, -2, 2], interpolation="antialiased")
    ax_b.set_facecolor(PAPEL)
    ax_b.set_xlim(C_MIN, C_VISTA)
    ax_b.set_xlabel("c (eje real)")
    ax_b.set_ylabel("$z$ a largo plazo")
    for i, (r_h, etiqueta) in enumerate(HITOS):
        for ax in (ax_m, ax_b):
            ax.axvline(c_desde_r(r_h), color=NARANJA, lw=1, ls="--")
        ax_b.text(c_desde_r(r_h), 1.55 - 0.35 * (i % 2), etiqueta.replace("\n", "\n"),
                  ha="center", va="center", fontsize=9, color=TINTA,
                  bbox=dict(fc=PAPEL, ec="none", alpha=0.85, pad=1.5))
    eje_r = ax_m.secondary_xaxis("top", functions=(r_desde_c, c_desde_r))
    eje_r.set_xlabel("tasa de crecimiento r de los conejos")
    eje_r.set_xticks([2.5, 3.0, 3.5, 4.0])
    ax_m.set_title("Cada bifurcación de los conejos coincide con un «bulbo» de Mandelbrot",
                   loc="left", pad=52)
    fig.savefig(os.path.join(args.salida, "04_mandelbrot_y_bifurcacion.png"), dpi=q["dpi"],
                facecolor=PAPEL, bbox_inches="tight")
    plt.close(fig)
    cronometrar("Bifurcación en c y figura conjunta", t)

    # 5. Animación --------------------------------------------------------
    avisar(f"5/7  Animación: {q['cuadros']} cuadros")
    t = time.time()
    carpeta_cuadros = os.path.join(args.salida, "cuadros")
    os.makedirs(carpeta_cuadros, exist_ok=True)
    r_anim = cuadros_r(q["cuadros"])
    dibujar_en_paralelo(_iniciar_dibujante, (achicar(dens_r), achicar(dens_c), achicar(mandel)),
                        trabajo_cuadros, r_anim, carpeta_cuadros, q["dpi"], nucleos)
    destino = armar_video(carpeta_cuadros, len(r_anim), os.path.join(args.salida, "05_animacion"))
    avisar(f"   animación guardada en {destino}")
    cronometrar("Animación", t)

    # 6. Vista 3D ----------------------------------------------------------
    q3 = CALIDADES_3D[args.calidad]
    avisar(f"6/7  Vista 3D: la bifurcación como tercer eje ({q3['cuadros']} cuadros de giro)")
    t = time.time()
    cortina = datos_cortina(q3["n_c"], q3["n_puntos"])
    piso = piso_mandelbrot(mandel, *q3["piso"])
    art = crear_figura_3d(piso, cortina)
    mirar_3d(art, 28, -62)
    art["fig"].savefig(os.path.join(args.salida, "06_vista_3d.png"), dpi=q["dpi"], facecolor=PAPEL)
    plt.close(art["fig"])
    carpeta_3d = os.path.join(args.salida, "cuadros_3d")
    os.makedirs(carpeta_3d, exist_ok=True)
    vistas = camino_camara(q3["cuadros"])
    dibujar_en_paralelo(_iniciar_dibujante_3d, (piso, cortina), trabajo_cuadros_3d, vistas,
                        carpeta_3d, q["dpi"], nucleos)
    destino = armar_video(carpeta_3d, len(vistas), os.path.join(args.salida, "07_giro_3d"))
    avisar(f"   giro 3D guardado en {destino}")
    cronometrar("Vista 3D", t)

    # 7. Mandelbrot elevado ------------------------------------------------
    qe = CALIDADES_ELEVADO[args.calidad]
    avisar(f"7/7  Mandelbrot elevado ({qe['grilla'][0]} × {qe['grilla'][1]} valores de c, "
           f"{qe['cuadros']} cuadros de giro)")
    t = time.time()
    elevado = datos_elevado(qe["grilla"], qe["n_trans"], qe["n_guardar"], nucleos)
    avisar(f"   {len(elevado[0]):,} puntos en 3D".replace(",", "."))
    art = crear_figura_elevada(elevado, piso, cortina)
    mirar_3d(art, 24, -58)
    art["fig"].savefig(os.path.join(args.salida, "08_mandelbrot_elevado.png"), dpi=q["dpi"],
                       facecolor=PAPEL)
    plt.close(art["fig"])
    carpeta_elev = os.path.join(args.salida, "cuadros_elevado")
    os.makedirs(carpeta_elev, exist_ok=True)
    vistas = camino_camara(qe["cuadros"])
    dibujar_en_paralelo(_iniciar_dibujante_elevado, (elevado, piso, cortina),
                        trabajo_cuadros_elevado, vistas, carpeta_elev, q["dpi"], nucleos)
    destino = armar_video(carpeta_elev, len(vistas), os.path.join(args.salida, "09_giro_elevado"))
    avisar(f"   giro guardado en {destino}")
    cronometrar("Mandelbrot elevado", t)

    # Resumen de tiempos ---------------------------------------------------
    total = time.time() - inicio_total
    with open(os.path.join(args.salida, "tiempos.txt"), "w", encoding="utf-8") as f:
        f.write(f"Calidad: {args.calidad} · núcleos: {nucleos}\n\n")
        for nombre, segundos in tiempos:
            f.write(f"{nombre:<40} {segundos:8.1f} s\n")
        f.write(f"{'TOTAL':<40} {total:8.1f} s\n")
    avisar(f"Terminado en {total / 60:.1f} minutos. Tiempos en {args.salida}/tiempos.txt")


if __name__ == "__main__":
    main()
