# 🌉 Optimización de Puentes con Algoritmos Genéticos

Sistema de optimización estructural que utiliza **algoritmos genéticos** para diseñar puentes tipo truss (armaduras de barras articuladas) que soporten una carga específica usando la menor cantidad de material posible.

![Estado del Proyecto](https://img.shields.io/badge/estado-activo-success)
![Python](https://img.shields.io/badge/python-3.8+-blue)
![Licencia](https://img.shields.io/badge/licencia-MIT-green)

## 📋 Descripción

Este proyecto combina **ingeniería estructural** y **computación evolutiva** para resolver un problema de optimización complejo: diseñar un puente que sea:
- ✅ Estructuralmente estable
- ✅ Capaz de soportar cargas específicas
- ✅ Con esfuerzos dentro de límites admisibles
- ✅ Con deformaciones mínimas
- ✅ Usando la menor cantidad de material posible

La evolución se visualiza en **tiempo real** en el navegador, mostrando cómo la geometría del puente mejora generación tras generación.

## 🎯 Características

- **Algoritmo Genético Completo**: Selección por torneo, cruce BLX-alpha, mutación gaussiana
- **Análisis Estructural Riguroso**: Método de rigidez directa (análisis matricial)
- **Visualización en Tiempo Real**: Canvas HTML5 con colores según esfuerzos
- **Controles Interactivos**: Ajuste de parámetros sin modificar código
- **Interfaz Moderna**: Diseño premium con glassmorphism y gradientes animados
- **Comunicación WebSocket**: Streaming de datos sin latencia

## 🏗️ Modelo Estructural

### Hipótesis y Simplificaciones

El sistema modela un **truss 2D** (armadura plana) con las siguientes características:

- **Barras articuladas**: Solo transmiten fuerzas axiales (tensión o compresión)
- **Sin momentos flectores**: Las uniones son rotulas ideales
- **Material elástico lineal**: Acero estructural (E = 200 GPa)
- **Análisis estático**: Cargas constantes, sin efectos dinámicos
- **Pequeñas deformaciones**: Teoría lineal de estructuras

### Método de Análisis

Utiliza el **método de rigidez directa** (Direct Stiffness Method):

1. **Ensamblaje de matriz de rigidez global**: K_global = Σ K_elemento
2. **Aplicación de condiciones de contorno**: Restricciones en apoyos
3. **Resolución del sistema**: K·u = F → u (desplazamientos)
4. **Cálculo de esfuerzos**: σ = (E/L)·[-c, -s, c, s]·u

Donde:
- `E`: Módulo de elasticidad
- `L`: Longitud de la barra
- `c, s`: cos(θ), sin(θ) del ángulo de la barra
- `u`: Vector de desplazamientos nodales

## 🧬 Algoritmo Genético

### Representación Genética

Los **genes** son las **coordenadas (x, y) de los nodos móviles**:

```
Genoma = [x₁, y₁, x₂, y₂, ..., xₙ, yₙ]
```

Los nodos fijos (apoyos) no evolucionan. La conectividad de barras es fija.

### Función de Fitness

Busca **minimizar el peso** mientras cumple restricciones:

```
fitness = -peso - penalizaciones

Penalizaciones:
- penalty_esfuerzos = 1000 · Σ max(0, |σᵢ| - σ_admisible)
- penalty_deformación = 500 · max(0, δ_max - δ_admisible)
- penalty_inválido = 10000 si la estructura es inestable
- penalty_longitud = 2000 · número_de_barras_fuera_de_límites
```

### Operadores Evolutivos

| Operador | Método | Descripción |
|----------|--------|-------------|
| **Selección** | Torneo (k=3) | Elige el mejor de 3 individuos aleatorios |
| **Cruce** | BLX-alpha (α=0.5) | Cruce aritmético con expansión del rango |
| **Mutación** | Gaussiana (σ=0.1) | Ruido normal proporcional al rango espacial |
| **Elitismo** | Top 2 | Los 2 mejores pasan directamente a la siguiente generación |

## 📁 Estructura del Proyecto

```
AloritmoEvolutivo/
├── backend/
│   ├── __init__.py
│   ├── config.py              # Configuración centralizada
│   ├── structural_model.py    # Modelo de truss y análisis estructural
│   ├── genetic_algorithm.py   # Algoritmo genético completo
│   └── server.py              # Servidor FastAPI con WebSocket
├── frontend/
│   ├── index.html             # Estructura HTML
│   ├── styles.css             # Estilos premium con glassmorphism
│   └── app.js                 # Lógica JavaScript y visualización
├── requirements.txt           # Dependencias Python
├── run.bat                    # Script de ejecución (Windows)
├── run.sh                     # Script de ejecución (Linux/macOS)
└── README.md                  # Este archivo
```

## 🚀 Instalación y Ejecución

### Requisitos Previos

- Python 3.8 o superior
- pip (gestor de paquetes de Python)
- Navegador web moderno (Chrome, Firefox, Edge)

### Ejecución Rápida

#### Windows

```bash
run.bat
```

#### Linux / macOS

```bash
chmod +x run.sh
./run.sh
```

### Ejecución Manual

1. **Instalar dependencias**:
   ```bash
   pip install -r requirements.txt
   ```

2. **Iniciar servidor**:
   ```bash
   python -m uvicorn backend.server:app --reload --host 0.0.0.0 --port 8000
   ```

3. **Abrir navegador**:
   ```
   http://localhost:8000
   ```

## 🎮 Uso de la Interfaz

### Panel de Control

1. **Ajustar parámetros** (opcional):
   - Tamaño de población: 20-200 individuos
   - Número de generaciones: 50-500
   - Probabilidad de cruce: 0.0-1.0
   - Probabilidad de mutación: 0.0-1.0

2. **Iniciar evolución**: Presionar botón "Iniciar"

3. **Controlar ejecución**:
   - **Pausar**: Detiene temporalmente la evolución
   - **Reanudar**: Continúa desde donde se pausó
   - **Reiniciar**: Comienza una nueva evolución

### Visualización

- **Barras**: Color según esfuerzo
  - 🟢 Verde: Compresión baja
  - 🔵 Azul: Compresión media
  - 🟡 Amarillo: Tensión media
  - 🔴 Rojo: Tensión alta

- **Nodos**:
  - ⚪ Círculo blanco: Nodo móvil
  - 🔷 Triángulo azul: Apoyo fijo (empotrado)
  - 🔶 Triángulo púrpura: Apoyo de rodillo

- **Cargas**: Flechas naranjas

### Estadísticas

El panel muestra en tiempo real:
- Generación actual
- Mejor fitness y fitness promedio
- Peso total del puente
- Esfuerzo máximo (comparado con límite admisible)
- Deformación máxima
- Estado de validez estructural

## ⚙️ Configuración Avanzada

Para modificar parámetros más profundos, edita `backend/config.py`:

### Propiedades del Material

```python
YOUNGS_MODULUS = 200e9      # Módulo de elasticidad (Pa)
DENSITY = 7850              # Densidad (kg/m³)
ALLOWABLE_STRESS = 150e6    # Esfuerzo admisible (Pa)
CROSS_SECTION_AREA = 0.001  # Área de sección (m²)
```

### Geometría del Puente

```python
BRIDGE_SPAN = 10.0          # Luz del puente (m)
MAX_HEIGHT = 5.0            # Altura máxima (m)
NUM_MOBILE_NODES = 5        # Número de nodos móviles

# Límites espaciales para cada nodo móvil
MOBILE_NODE_BOUNDS = [
    (x_min, x_max, y_min, y_max),
    ...
]
```

### Conectividad de Barras

```python
# Definir qué nodos están conectados
BAR_CONNECTIVITY = [
    (0, 2),  # Barra entre nodo 0 y nodo 2
    (2, 3),
    ...
]
```

### Cargas Aplicadas

```python
# Cargas puntuales: (índice_nodo, fuerza_x, fuerza_y)
POINT_LOADS = [
    (4, 0.0, -50000.0),  # 50 kN hacia abajo en nodo 4
]
```

## 📊 Ejemplos de Resultados

### Configuración por Defecto

- **Puente**: 10 metros de luz, 5 nodos móviles
- **Carga**: 50 kN en el centro
- **Población**: 50 individuos
- **Generaciones**: 100

**Resultados típicos**:
- Peso inicial: ~200-300 kg
- Peso final: ~120-150 kg (reducción del 40-50%)
- Convergencia: ~50-70 generaciones
- Geometría final: Tipo arco o Warren truss

### Evolución Observable

1. **Generaciones 0-20**: Exploración amplia, muchas estructuras inválidas
2. **Generaciones 20-50**: Convergencia hacia formas estables (arcos, triangulaciones)
3. **Generaciones 50-100**: Refinamiento fino, optimización de alturas y ángulos

## 🔬 Fundamentos Teóricos

### Referencias de Ingeniería Estructural

- **Análisis Matricial**: Método de rigidez directa (Przemieniecki, 1968)
- **Trusses 2D**: Teoría de estructuras articuladas (Timoshenko, 1956)
- **Criterios de diseño**: Eurocódigo 3 (EN 1993-1-1)

### Referencias de Algoritmos Genéticos

- **Operadores**: Goldberg, D. E. (1989). "Genetic Algorithms in Search, Optimization, and Machine Learning"
- **BLX-alpha**: Eshelman & Schaffer (1993). "Real-Coded Genetic Algorithms"
- **Optimización estructural**: Rajeev & Krishnamoorthy (1992). "Discrete Optimization of Structures Using Genetic Algorithms"

## 🛠️ Tecnologías Utilizadas

### Backend
- **Python 3.8+**: Lenguaje principal
- **FastAPI**: Framework web asíncrono
- **Uvicorn**: Servidor ASGI
- **NumPy**: Cálculos matriciales
- **SciPy**: Álgebra lineal

### Frontend
- **HTML5**: Estructura
- **CSS3**: Estilos (glassmorphism, gradientes)
- **JavaScript (Vanilla)**: Lógica y visualización
- **Canvas API**: Renderizado del truss
- **WebSocket API**: Comunicación en tiempo real

## 🐛 Solución de Problemas

### El servidor no inicia

- Verifica que Python 3.8+ esté instalado: `python --version`
- Instala dependencias: `pip install -r requirements.txt`
- Verifica que el puerto 8000 esté libre

### La visualización no se actualiza

- Abre la consola del navegador (F12) y busca errores
- Verifica que el WebSocket esté conectado (indicador verde)
- Recarga la página (F5)

### Estructuras siempre inválidas

- Revisa la conectividad de barras en `config.py`
- Asegúrate de que hay suficientes barras para estabilidad
- Verifica que los límites espaciales permitan geometrías válidas

## 📝 Licencia

Este proyecto está bajo la Licencia MIT. Consulta el archivo `LICENSE` para más detalles.

## 🤝 Contribuciones

Las contribuciones son bienvenidas. Por favor:

1. Fork el proyecto
2. Crea una rama para tu feature (`git checkout -b feature/AmazingFeature`)
3. Commit tus cambios (`git commit -m 'Add some AmazingFeature'`)
4. Push a la rama (`git push origin feature/AmazingFeature`)
5. Abre un Pull Request

## 👨‍💻 Autor

Desarrollado con ❤️ usando Algoritmos Genéticos y Análisis Estructural

## 🙏 Agradecimientos

- Comunidad de Python y FastAPI
- Investigadores en optimización estructural evolutiva
- Comunidad de ingeniería estructural

---

**¿Preguntas o sugerencias?** Abre un issue en el repositorio.

**¡Disfruta optimizando puentes! 🌉✨**
