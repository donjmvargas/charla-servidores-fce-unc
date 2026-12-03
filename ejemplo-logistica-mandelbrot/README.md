# De los conejos al conjunto de Mandelbrot

Parte de la [charla sobre el servidor de cómputo de la FCE-UNC](../README.md). Un ejemplo de cómputo científico para aprender a usar el **servidor de la FCE-UNC** y el **JupyterHub de la UNC**: la sucesión logística (una población de conejos), su diagrama de bifurcación y su vínculo con el conjunto de Mandelbrot, con animaciones y vistas en 3D.

El mismo cálculo viene en dos versiones:

| Archivo | Para qué |
|---|---|
| `logistica_mandelbrot.ipynb` | Notebook con explicaciones paso a paso. Usa un núcleo y tarda unos 3 minutos. Para JupyterHub o el servidor. |
| `logistica_mandelbrot.py` | Script con las mismas cuentas, repartidas entre varios núcleos. Para dejar corriendo en el servidor con `tmux`. |
| `comandos_tmux.txt` | Paso a paso para lanzar el script en tmux, salir sin cortar el cálculo y volver a entrar. |
| `prompt_logistica_mandelbrot.md` | Un prompt para pedirle a un asistente de IA que reproduzca el notebook y el script. |

No hace falta saber programar para usarlos: el notebook se ejecuta celda por celda y el script se lanza con un solo comando. El notebook está guardado sin resultados, para que pese poco: los gráficos y las animaciones aparecen al ejecutarlo.

![Diagrama de bifurcación alineado con el conjunto de Mandelbrot](figuras/03_mandelbrot_y_bifurcacion.png)

## Qué muestra

1. **Los conejos.** La regla $x_{n+1} = r\,x_n(1 - x_n)$, donde $x_n$ es la población (como fracción del máximo) y $r$ la tasa de crecimiento. Según $r$, la población converge, oscila o se vuelve caótica.
2. **El diagrama de bifurcación.** Los valores a largo plazo para cada $r$: una línea, dos, cuatro… y el caos desde $r \approx 3{,}57$.
3. **El conjunto de Mandelbrot.** Los puntos $c$ para los que $z_{n+1} = z_n^2 + c$, con $z_0 = 0$, queda acotada.
4. **El vínculo.** Con el cambio de variable $z = r(\tfrac12 - x)$, la regla de los conejos se convierte en $z \mapsto z^2 + c$ con $c = r(2-r)/4$. Cada bifurcación de los conejos cae en el borde de un bulbo del conjunto de Mandelbrot.
5. **Una animación** que recorre $r$ de 2,6 a 4 en cuatro paneles.
6. **La bifurcación como tercer eje**, parada sobre el eje real del conjunto de Mandelbrot.
7. **El conjunto de Mandelbrot elevado**: cada punto sube a la altura de los valores que visita $z$ a largo plazo. Hay una lámina sobre el cardioide, dos sobre el primer bulbo, tres sobre los de período 3… y de costado el perfil reproduce el diagrama de bifurcación.

El notebook incluye la explicación teórica de cada paso: el cambio de variable, la estabilidad de los ciclos (el multiplicador), por qué cada bifurcación ocurre en el borde de un bulbo y las fórmulas de las láminas.

| Convergencia, oscilación y caos | El conjunto de Mandelbrot, elevado |
|---|---|
| ![Series de la población](figuras/01_series.png) | ![Mandelbrot elevado](figuras/05_mandelbrot_elevado.png) |

### Animaciones

![Animación: recorrido de r de 2,6 a 4](figuras/animacion.gif)

| La bifurcación como tercer eje | El conjunto de Mandelbrot elevado |
|---|---|
| ![Giro 3D](figuras/giro_3d.gif) | ![Giro del Mandelbrot elevado](figuras/giro_elevado.gif) |

## Cómo usarlo

### En el JupyterHub de la UNC

1. Entrar a <https://lab.ccad.unc.edu.ar> con la cuenta UNC.
2. Subir `logistica_mandelbrot.ipynb`.
3. Menú *Run → Run All Cells*.

### En el servidor de la FCE, con tmux

```bash
ssh usuario@servidor                     # conectarse
git clone https://github.com/donjmvargas/charla-servidores-fce-unc.git
cd charla-servidores-fce-unc/ejemplo-logistica-mandelbrot
tmux new -s logistica                    # crear una sesión de tmux
python3 logistica_mandelbrot.py --calidad alta --nucleos 8
# Ctrl+b y luego d: desengancharse (el cálculo sigue corriendo)
# Más tarde, desde cualquier lugar:
ssh usuario@servidor
tmux attach -t logistica
```

Opciones del script:

| Opción | Valores | Por defecto |
|---|---|---|
| `--calidad` | `baja`, `media`, `alta` | `media` |
| `--nucleos` | cantidad de núcleos | 8 (para dejar lugar a otras personas) |
| `--salida` | carpeta de resultados | `resultados_logistica` |

Resultados que guarda en la carpeta de salida:

| Archivo | Contenido |
|---|---|
| `01_series.png`, `02_sensibilidad.png` | convergencia, oscilación y caos |
| `03_bifurcacion_logistica.png` | diagrama de bifurcación de los conejos |
| `04_mandelbrot_y_bifurcacion.png` | la bifurcación alineada con Mandelbrot |
| `05_animacion.mp4` | recorrido de $r$ en cuatro paneles |
| `06_vista_3d.png`, `07_giro_3d.mp4` | la bifurcación como tercer eje |
| `08_mandelbrot_elevado.png`, `09_giro_elevado.mp4` | el conjunto de Mandelbrot elevado |
| `tiempos.txt` | cuánto tardó cada paso |

Si `ffmpeg` no está instalado, los videos se guardan como `.gif`.

### Comparar núcleos

```bash
python3 logistica_mandelbrot.py --calidad media --nucleos 1 --salida prueba_1
python3 logistica_mandelbrot.py --calidad media --nucleos 8 --salida prueba_8
```

y comparar `prueba_1/tiempos.txt` con `prueba_8/tiempos.txt`.

## Requisitos

Python 3.9 o posterior, con `numpy` y `matplotlib` (ver `requirements.txt`). En el JupyterHub de la UNC ya suelen estar instalados.

```bash
pip install -r requirements.txt
```

## Autor y licencia

José M. Vargas, Facultad de Ciencias Económicas, Universidad Nacional de Córdoba.

Material publicado bajo licencia [Creative Commons Atribución-NoComercial 4.0 Internacional (CC BY-NC 4.0)](https://creativecommons.org/licenses/by-nc/4.0/deed.es); ver [LICENSE](../LICENSE).
