# Un servidor para investigar

Materiales de la charla sobre el **servidor de cómputo de la Facultad de Ciencias Económicas de la Universidad Nacional de Córdoba (FCE-UNC)**: qué es un servidor, cómo conectarse desde la oficina o la casa, cómo dejar trabajos corriendo y cuánto tiempo puede ahorrar. El servidor de la FCE se presenta como un **primer escalón** hacia la infraestructura de cómputo de la UNC (JupyterHub y los clústeres de UNC Supercómputo, como Helvetios).

![Diagrama de bifurcación alineado con el conjunto de Mandelbrot](ejemplo-logistica-mandelbrot/figuras/03_mandelbrot_y_bifurcacion.png)

## Contenido

| Carpeta | Qué hay |
|---|---|
| [`presentacion/`](presentacion/) | La presentación en PDF (37 diapositivas) y los tres videos que se muestran en ella |
| [`ejemplo-logistica-mandelbrot/`](ejemplo-logistica-mandelbrot/) | Un ejemplo para correr en JupyterHub y en el servidor: de la sucesión logística (una población de conejos) al conjunto de Mandelbrot, con un notebook explicado y un script para lanzar con `tmux` |

## La presentación

[`presentacion/charla-servidores-fce-unc.pdf`](presentacion/charla-servidores-fce-unc.pdf)

1. **Por qué ahora.** Los datos y los modelos crecieron: microdatos censales, *machine learning*, simulaciones con miles de réplicas.
2. **Qué es un servidor** y en qué se diferencia de una notebook o una PC de escritorio. El servidor de la FCE: HPE ProLiant DL380 Gen9, 2 × Intel Xeon E5-2660 v4 (28 núcleos, 56 hilos), unos 200 GB de RAM.
3. **La conexión SSH**, con un diagrama de lo que viaja por el túnel cifrado.
4. **Desde la oficina o la casa**: con una terminal o con VS Code (Remote-SSH), y cómo llevar y traer archivos.
5. **tmux**: dejar un cálculo corriendo y desconectarse.
6. **Stata 17** en el servidor: con ventanas desde la FCE, por sintaxis desde cualquier lugar.
7. **PC vs servidor**: cómo estimar tiempos y ejemplos (Monte Carlo, bosques aleatorios, límites de memoria y cuándo conviene la PC).
8. **Más allá de la FCE**: la escalera de cómputo (PC → servidor FCE → JupyterHub UNC → Helvetios).
9. **Cómo empezar** y una guía rápida para elegir el recurso.
10. **Anexo**: el ejemplo de los conejos y el conjunto de Mandelbrot.

Los videos de [`presentacion/videos/`](presentacion/videos/) son las animaciones del anexo: el recorrido de la tasa de crecimiento en cuatro paneles, la bifurcación como tercer eje del conjunto de Mandelbrot y el conjunto de Mandelbrot elevado.

## El ejemplo

```bash
git clone https://github.com/donjmvargas/charla-servidores-fce-unc.git
cd charla-servidores-fce-unc/ejemplo-logistica-mandelbrot
```

- **En el JupyterHub de la UNC** (<https://lab.ccad.unc.edu.ar>): subir `logistica_mandelbrot.ipynb` y ejecutar todas las celdas.
- **En el servidor, con tmux**: `python3 logistica_mandelbrot.py --calidad alta --nucleos 8`.

Las instrucciones completas están en el [README del ejemplo](ejemplo-logistica-mandelbrot/README.md).

## Autor y licencia

José M. Vargas, Facultad de Ciencias Económicas, Universidad Nacional de Córdoba.

Material publicado bajo licencia [Creative Commons Atribución-NoComercial 4.0 Internacional (CC BY-NC 4.0)](https://creativecommons.org/licenses/by-nc/4.0/deed.es); ver [LICENSE](LICENSE).
