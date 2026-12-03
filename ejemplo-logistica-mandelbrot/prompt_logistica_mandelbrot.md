# Prompt para reproducir el ejemplo «De los conejos al conjunto de Mandelbrot»

Copiar el texto que sigue (desde «Tarea» hasta el final) y pegarlo en un asistente de IA con capacidad de escribir y ejecutar código. Produce los dos archivos del ejemplo: el notebook `logistica_mandelbrot.ipynb` y el script `logistica_mandelbrot.py`.

---

## Tarea

Escribí dos archivos de Python que hagan el mismo cálculo científico, en castellano rioplatense:

1. `logistica_mandelbrot.ipynb`: un **notebook de Jupyter** explicado paso a paso, para correr en el JupyterHub de la Universidad Nacional de Córdoba o en un servidor. Usa un solo núcleo y debe tardar unos pocos minutos.
2. `logistica_mandelbrot.py`: un **script** que haga las mismas cuentas a mayor escala, repartidas entre varios núcleos, para lanzarlo en un servidor dentro de `tmux` y dejarlo corriendo sin estar conectado.

Contexto: es el ejemplo de una charla para docentes e investigadores de una facultad de Ciencias Económicas que nunca usaron un servidor. **Los destinatarios no saben programar**: el código tiene que ser estilo guion (*scripting*), autosuficiente, con nombres de variables y comentarios en castellano, y con celdas de texto que expliquen cada paso. Nada de clases ni de abstracciones innecesarias.

Requisitos técnicos: solo `numpy` y `matplotlib` (más `Pillow`, que viene con matplotlib). Todo vectorizado con numpy. Números en los textos y gráficos con **coma decimal** (por ejemplo `3,449`).

## Estilo visual (común a los dos archivos)

- Colores: tinta `#12202F`, papel (fondo de figuras y ejes) `#F6F5F1`, naranja `#E8833A`, azul `#2E86AB`, gris de texto secundario `#4A5568`.
- Mapas de color con `LinearSegmentedColormap.from_list`:
  - densidad (diagramas de bifurcación): `[papel, "#9DB4C4", tinta]`;
  - Mandelbrot: `[papel, "#9DC3D6", azul, naranja]`, con `set_bad(tinta)` para que los puntos del conjunto (NaN) se pinten oscuros;
  - altura (Mandelbrot elevado): `[tinta, azul, "#5FA8CC"]`.
- Títulos de los ejes alineados a la izquierda (`loc="left"`).
- Valores donde cambia el comportamiento (los «hitos»), marcados con líneas punteadas: `r = 3` (período 2), `r = 1 + √6 ≈ 3,449` (período 4), `r ≈ 3,569946` (comienza el caos), `r = 1 + √8 ≈ 3,828` (ventana de período 3).

## Constantes y funciones compartidas

- `R_MIN, R_MAX = 2.5, 4.0`; `C_MIN, C_MAX = -2.05, 0.55` (rango real que se calcula del plano de Mandelbrot); `C_VISTA = 0.30` (hasta dónde se muestra junto a la bifurcación); `Y_MANDEL = 1.15`; `N_TRANSITORIO = 1500` (iteraciones que se descartan); `PISO_3D = -2.05`.
- `serie_logistica(r, x0=0.2, n=60)`: los primeros n años de `x_{n+1} = r x_n (1 − x_n)`.
- `c_desde_r(r) = r(2 − r)/4` y su inversa `r_desde_c(c) = 1 + sqrt(1 − 4c)`.
- `periodo_atractor(r, tol=1e-6, p_max=64)`: itera 20.000 veces desde 0,2, observa 512 valores más y devuelve el menor p tal que la serie se repite cada p pasos, o `None` si no hay (caos).
- `describir(p)`: «converge a un valor fijo», «oscila entre 2 valores», «ciclo de p valores» o «caos: nunca se repite».
- `coma(numero, decimales=3)`: formatea con coma decimal.
- `densidad_columnas(valores, vmin, vmax, alto)`: convierte una matriz (años × columnas) en un histograma por columnas con `np.bincount` (rápido, sin bucles por columna).
- `tono(densidad)`: `log1p` de los conteos, dividido por el percentil 80 de los valores positivos y recortado a [0, 1], para que los diagramas no salgan pálidos.
- `mandelbrot(x_valores, y_valores, max_iter)`: tiempo de escape suavizado (`k + 1 − log2(log|z|)`, radio de escape 4); NaN dentro del conjunto. Para que sea rápido, en cada iteración se descartan los puntos que ya escaparon (se trabaja solo con los que siguen).

## Estructura del notebook (secciones)

La introducción va sin número; las secciones siguientes se numeran del 1 al 12 en el notebook (aquí aparecen como ítems 2 a 13). Cada sección tiene una celda de texto (Markdown con fórmulas en LaTeX) y, si corresponde, una celda de código que imprime cuánto tardó el cálculo.

1. **Título e introducción.** Qué muestra el notebook, cómo usarlo («Run → Run All Cells»), dónde correrlo (JupyterHub `lab.ccad.unc.edu.ar` con la cuenta UNC; el servidor de la FCE; el script para la versión grande).
2. **Preparar las herramientas.** Importaciones, colores, `plt.rcParams` con el color papel.
3. **Los conejos.** Explicar la regla: `x_n` es la población como fracción del máximo, `r` la tasa de crecimiento, `(1 − x_n)` el freno por falta de comida. Imprimir los primeros 12 años con `r = 2,8`.
4. **Tres comportamientos.** Figura 2 × 2 con las series para `r = 2,8; 3,2; 3,5; 3,9`, cada una titulada con `describir(periodo_atractor(r))`. Luego la **sensibilidad a las condiciones iniciales**: con `r = 3,9`, dos series que empiezan en 0,2 y 0,2000001, e imprimir la diferencia en los años 0, 10, 20, 30 y 40.
5. **Diagrama de bifurcación.** `N_R = 3000` valores de r, 1.500 años descartados, `N_GUARDAR = 400` años anotados, todos los r a la vez (vectorizado). Dibujar con `imshow(tono(densidad))`, líneas en los hitos con sus etiquetas escalonadas en dos alturas para que no se pisen. Mencionar la constante de Feigenbaum (≈ 4,669) y la ventana de período 3.
6. **El conjunto de Mandelbrot.** Explicar `z_{n+1} = z_n² + c`, `z_0 = 0`, acotado o no. Grilla de 1600 × 720 puntos, `ITER_M = 300`. Figura con proporción real.
7. **El vínculo: un cambio de variable.** Con `z = r(1/2 − x)` y `c = r(2 − r)/4` la regla logística se vuelve `z → z² + c` (mostrar que `x(1 − x) = 1/4 − z²/r²`). Tabla de correspondencias r ↔ c: r = 1 ↔ c = 1/4; r = 2 ↔ c = 0; r = 3 ↔ c = −3/4; r = 1+√6 ↔ c = −5/4; r ≈ 3,5699 ↔ c ≈ −1,401; r = 1+√8 ↔ c = −7/4; r = 4 ↔ c = −2. Verificación numérica con `r = 3,2`: tabla de 11 años con x, r(1/2 − x) y la z de Mandelbrot, y la diferencia máxima (≈ 1e−16).
8. **La bifurcación sobre el eje real de Mandelbrot.** Bifurcación de `z → z² + c` para c real entre −2 y 0,25 desde z = 0 (rango vertical −2 a 2). Figura de dos paneles con el mismo eje horizontal (`sharex`): arriba Mandelbrot (parte imaginaria ±0,9), abajo la bifurcación; líneas punteadas en los c de los hitos, etiquetas con fondo papel, y un eje secundario arriba con la escala de r (`secondary_xaxis("top", functions=(r_desde_c, c_desde_r))`, marcas 2,5; 3; 3,5; 4). Título: «Cada bifurcación de los conejos coincide con un «bulbo» de Mandelbrot».
9. **La animación.** `N_CUADROS = 90`. Figura de 14 × 7,875 pulgadas (16:9) con grilla 2 × 2 (`width_ratios=[1, 1.25]`):
   - arriba a la izquierda, la serie de la población (50 años) para el r actual;
   - abajo a la izquierda, la bifurcación logística con una línea naranja vertical en r;
   - arriba a la derecha, Mandelbrot (eje real hasta `C_VISTA`, imaginario ±0,75) con un círculo en c y, en naranja, los 64 valores de largo plazo convertidos a z = r(1/2 − x), sobre el eje real;
   - abajo a la derecha, la bifurcación en c con una línea vertical en c y los mismos valores en naranja;
   - título grande: «r = 3,741 → c = r(2 − r)/4 = −1,628»; subtítulo: «Población a largo plazo: …» con `describir`.
   Los valores de r van de 2,6 a 3,4 en la primera cuarta parte de los cuadros y de 3,4 a 4,0 en el resto. Armar la figura una sola vez y actualizar solo los datos en cada cuadro (`FuncAnimation`); guardar como GIF con `PillowWriter(fps=10)` a `dpi=60` y mostrarlo con `IPython.display.Image`.
10. **Teoría: la bifurcación como tercer eje.** Celda de texto con subsecciones:
    - qué guarda cada gráfico: Mandelbrot guarda «acotada sí/no»; la bifurcación, a qué valores se acerca z; el gráfico combinado agrega esos valores como tercera coordenada `(Re c, Im c, z∞)`;
    - por qué la bifurcación queda sobre el eje real: con c real y z_0 = 0 todos los z_n son reales; para c complejo harían falta dos ejes más; los conejos solo «ven» esa línea del conjunto;
    - estabilidad y multiplicador: punto fijo atractivo si `|2z*| < 1`; con `μ = 2z*`, `c = μ/2 − μ²/4` y `|μ| < 1` describe el cardioide (en el eje real, de 1/4 a −3/4). Ciclo de período 2: `z_1 + z_2 = −1`, `z_1 z_2 = c + 1`, multiplicador `4(c + 1)`, atractivo en el disco `|c + 1| < 1/4` (en el eje real, de −5/4 a −3/4). Cada bulbo es la región donde un ciclo de período 4, 8… es atractivo, y su borde es donde nace el siguiente;
    - el mismo multiplicador en los conejos: el punto fijo `x* = 1 − 1/r` tiene multiplicador `2 − r`; reemplazado en la fórmula del cardioide da `c = r(2 − r)/4`: el cambio de variable conserva la estabilidad (r = 3 ↔ c = −3/4; r = 1+√6 ↔ c = −5/4);
    - caos y copias: los bulbos se acumulan en c ≈ −1,4012 (r ≈ 3,5699) con la razón de Feigenbaum; las ventanas de orden (período 3 en c = −7/4) aparecen donde la antena atraviesa copias pequeñas del conjunto.
11. **El gráfico en 3D.** El conjunto de Mandelbrot como **piso** (`plot_surface` a la altura `PISO_3D`, con `facecolors` calculados desde la imagen de Mandelbrot reducida a 300 × 130 baldosas, `shade=False`), una línea naranja sobre su eje real, líneas punteadas grises desde el piso hasta la altura 2 en los c de los hitos, y la **cortina**: la bifurcación de `z → z² + c` para 1200 valores de c entre −2 y 0,25 y 100 iteraciones anotadas, como puntos naranjas `(c, 0, z)` (quitar duplicados con `np.unique` después de redondear). Usar `computed_zorder=False` y dibujar en orden piso → líneas → puntos. `set_box_aspect((C_MAX − C_MIN, 2·Y_MANDEL, 2.4))`, marcas en y = −1, 0, 1 y en z = −2…2, paneles de color papel. Vista fija `elev=28, azim=−62`. Luego un **giro de cámara** de 72 cuadros (GIF a 12 fps, dpi 60) con este recorrido, suavizado con `0,5 − 0,5·cos(πt)`:
    - una pausa desde arriba (`elev=89, azim=−90`): se ve solo Mandelbrot;
    - bajada de `elev` 89 → 22;
    - a `elev=22`, un vaivén de `azim` −90 → −35 → −90 (con `sin(πt)`);
    - bajada de `elev` 22 → 0 (de costado: se ve solo la bifurcación) y una pausa final.
    El título de cada cuadro cambia según la elevación: «Desde arriba: el conjunto de Mandelbrot» (elev ≥ 80), «De costado: el diagrama de bifurcación» (elev ≤ 3) o «La bifurcación levanta un tercer eje sobre el eje real».
12. **El conjunto de Mandelbrot, elevado.** Cada punto c del conjunto sube a la altura `Re(z)` de los valores de su ciclo a largo plazo. Teoría en Markdown:
    - por qué la parte real: es una proyección que, sobre el eje real, coincide con la bifurcación;
    - una lámina por cada valor del ciclo: cardioide `z* = (1 − √(1 − 4c))/2` (una lámina, de 1/2 a −1/2 en el eje real); primer bulbo `z_{1,2} = (−1 ± √(−3 − 4c))/2` (dos láminas simétricas respecto de la altura −1/2; en c = −1 el ciclo es 0 → −1 → 0); bulbos de período 3, 4, 5…: tres, cuatro, cinco láminas (mencionar el «conejo de Douady», el conjunto de Julia de un c en el bulbo de período 3 de arriba);
    - donde dos bulbos se tocan las láminas se unen: esa unión es la bifurcación;
    - desde arriba se ve la forma del conjunto; de costado, el perfil reproduce el diagrama de bifurcación;
    - detalle numérico: cerca del borde de un bulbo el ciclo converge muy lento y deja estrías verticales; se detecta el período de cada c y se descartan los que no se estabilizaron.
    Cálculo: grilla de 440 × 360 valores de c, 1000 iteraciones descartadas (eliminando cada 10 iteraciones los que escaparon, `|z|² > 4`), 32 iteraciones guardadas como complejos; se quitan los que escapan en ese tramo; para cada c se busca el menor p ≤ 16 con `max|z_{k+p} − z_k| < 1e−4`; los c sin período se descartan; cada c con período p aporta p puntos `(Re c, Im c, Re z_k)`. Figura: piso de Mandelbrot semitransparente (`alpha=0.5`), los puntos coloreados por altura (mapa «altura», `vmin=−1.6, vmax=1.0`, `s=0.8`, `alpha=0.7`), y encima la cortina naranja del paso anterior; vista fija `elev=24, azim=−58` y el mismo giro de cámara, con los títulos «Desde arriba: el conjunto de Mandelbrot (el color indica la altura)», «El conjunto de Mandelbrot, elevado: una lámina por cada valor del ciclo» y «De costado: la bifurcación aparece como el perfil de las láminas».
13. **Lo mismo, a lo grande: el servidor de la FCE con tmux.** Explicar qué cambia en el script (núcleos, archivos de salida, calidad alta) con los comandos de tmux y la comparación de tiempos con `--nucleos 1` y `--nucleos 8`.

Guardar el notebook **sin resultados de ejecución** (sin salidas ni contadores) para que pese poco.

## El script `logistica_mandelbrot.py`

- Encabezado (docstring) en castellano: qué hace, cómo lanzarlo en el servidor con tmux paso a paso, las opciones y la lista de archivos que genera.
- `matplotlib.use("Agg")` (sin ventanas).
- Opciones con `argparse`: `--calidad` (`baja`, `media`, `alta`; por defecto `media`), `--nucleos` (por defecto `min(8, os.cpu_count())`, para dejar lugar a otras personas en un servidor compartido), `--salida` (por defecto `resultados_logistica`).
- Niveles de calidad:

| Calidad | valores de r | años anotados | Mandelbrot (puntos, iteraciones) | cuadros de animación | dpi |
|---|---|---|---|---|---|
| baja | 1.200 | 200 | 1000 × 500, 200 | 60 | 80 |
| media | 4.000 | 400 | 2600 × 1300, 500 | 150 | 100 |
| alta | 10.000 | 1.000 | 6600 × 3200, 1500 | 300 | 150 |

| Calidad | Vista 3D: valores de c, años, piso, cuadros | Mandelbrot elevado: grilla, iteraciones descartadas, guardadas, cuadros |
|---|---|---|
| baja | 700, 60, 220 × 100, 48 | 320 × 260, 600, 24, 48 |
| media | 1.500, 120, 340 × 150, 120 | 640 × 520, 1200, 32, 120 |
| alta | 3.500, 250, 560 × 250, 240 | 1300 × 1050, 2500, 48, 240 |

- **Reparto entre núcleos** con `concurrent.futures.ProcessPoolExecutor` y `functools.partial` (funciones definidas a nivel de módulo, `if __name__ == "__main__":`):
  - bifurcación en r y en c: por trozos de valores (`np.array_split` en `nucleos × 4` trozos), y se unen con `np.hstack`;
  - Mandelbrot y Mandelbrot elevado: por franjas de filas;
  - animaciones: cada proceso arma **su propia figura una sola vez** (con `initializer` e `initargs`), recibe un grupo de cuadros (`numerados[i::nucleos]`) y guarda cada uno como `cuadro_0000.png`; para dibujar más rápido, las imágenes grandes se reducen a no más de 1600 columnas;
  - con `--nucleos 1` todo corre en el proceso principal, sin pool.
- Los cuadros se unen con `ffmpeg` si está instalado (15 cuadros por segundo, `libx264`, `-preset veryfast`, `yuv420p`, con relleno a dimensiones pares); si no, en un GIF con Pillow.
- Avance impreso con la hora y `flush=True` (para verlo al volver a la sesión de tmux), numerado `1/7 … 7/7`, con el tiempo de cada paso.
- Pasos y archivos de salida:
  1. `01_series.png`, `02_sensibilidad.png`;
  2. `03_bifurcacion_logistica.png`;
  3. cálculo del Mandelbrot;
  4. `04_mandelbrot_y_bifurcacion.png`;
  5. `05_animacion.mp4` (cuadros en `cuadros/`);
  6. `06_vista_3d.png`, `07_giro_3d.mp4` (cuadros en `cuadros_3d/`);
  7. `08_mandelbrot_elevado.png`, `09_giro_elevado.mp4` (cuadros en `cuadros_elevado/`).
- Al final, `tiempos.txt` con la calidad, los núcleos, el tiempo de cada paso y el total.

## Verificación

- Correr el script con `--calidad baja --nucleos 2` y revisar las figuras.
- Ejecutar el notebook completo (`jupyter nbconvert --execute`) y comprobar que no hay errores; después guardarlo sin resultados (`--ClearOutputPreprocessor.enabled=True`).
- Comprobar numéricamente las fórmulas: para c = −1 + 0,1i el ciclo de período 2 coincide con `(−1 ± √(−3 − 4c))/2`; para c = 0,1 + 0,3i el punto fijo coincide con `(1 − √(1 − 4c))/2`.
