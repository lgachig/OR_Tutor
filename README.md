# 🎓 OR TUTOR: Plataforma Definitiva de Investigación de Operaciones

¡Bienvenido a **OR TUTOR**! Esta es una plataforma integral, robusta y altamente interactiva de aprendizaje y resolución de problemas para Investigación de Operaciones (Operations Research). 

Este sistema combina un **motor matemático de alta precisión** con la potencia de la **Inteligencia Artificial (LLMs y RAG)**, actuando como un tutor virtual capaz no solo de resolver problemas complejos paso a paso, sino de razonar sobre ellos, retener contexto de la conversación, explicar variables holgura, precios sombra, y recalcular sobre la marcha ante cualquier cambio de variables.

---

## 🚀 Características Principales y Arquitectura

*   **🧮 Motor Matemático Robusto:** Construido en Python, el backend es capaz de plantear y resolver modelos de:
    *   **Programación Lineal (LP)** (Maximización, Minimización, análisis de sensibilidad).
    *   **Modelo de Transporte** (Balanceado y desbalanceado, minimización de costos logísticos).
    *   **Redes y Grafos** (Ruta más corta, Árbol de expansión mínima - MST).
    *   **Programación Lineal Entera (ILP)** (Problema de la Mochila / Knapsack Problem).
    *   **Programación Dinámica** (Asignación de presupuestos y recursos en etapas).
    *   **Inventarios** (Modelo clásico EOQ, cálculo de reorden).
*   **🧠 Asistente Inteligente (LLM):** Un motor agnóstico que soporta los mejores modelos comerciales (Google Gemini 2.5 Flash / Pro) y modelos locales de código abierto a través de **Ollama** (Qwen 2.5, Llama, etc.). El LLM interpreta lenguaje natural, extrae las variables del problema y redacta explicaciones amigables basadas en los cálculos exactos.
*   **📚 Memoria de Contexto (RAG):** Integración nativa con **ChromaDB** para mantener un historial semántico de la conversación. Esto le permite al Tutor "recordar" qué problema acaba de resolver para que el alumno pueda realizar preguntas analíticas de seguimiento (ej. *"¿Por qué la planta 1 no se usó al 100%?"*). *Nota: La base de datos vectorial pre-entrenada de ChromaDB se incluye en este repositorio.*
*   **🔄 Recálculo Dinámico e Interactivo:** El estudiante puede desafiar al tutor agregando condiciones (*"¿Qué pasa si el costo de envío aumenta a $15?"*). El sistema cruza su memoria RAG con el LLM para identificar qué parámetro matemático cambiar, reconstruye el modelo y vuelve a calcular en segundos.
*   **🎨 Interfaz Moderna y Premium:** Frontend Single-Page Application construido sobre React, Vite y Tailwind CSS, ofreciendo animaciones suaves, gráficos de visualización, tema oscuro, soporte para sintaxis matemática (KaTeX/LaTeX) y renderizado de tablas responsivas.

---

## 🛠️ Stack Tecnológico Completo

*   **Frontend:** React 18, Vite, Tailwind CSS v4, Radix UI (Componentes accesibles), Recharts (Gráficos), Framer Motion / tw-animate-css (Animaciones), React Markdown (KaTeX).
*   **Backend:** Python 3.9+, FastAPI (API REST asíncrona), SQLModel / SQLAlchemy (ORM), PuLP (Solver lineal/entero), NetworkX & SciPy (Teoría de grafos y matemáticas puras).
*   **Bases de Datos:** PostgreSQL (Relacional para usuarios/sesiones), ChromaDB (Vectorial embebida para RAG).
*   **IA & LLM:** Google Gemini API, Ollama (Local LLM), LangChain (Orquestación RAG).
*   **Infraestructura:** Docker & Docker Compose.

---

## ⚙️ REQUISITOS PREVIOS (Instalación Obligatoria)

Para que este monstruo funcione al 100% de su capacidad en tu máquina local, debes tener todo este software instalado **antes de continuar**:

1.  **[Node.js](https://nodejs.org/):** (Versión 18 o superior). Necesario para levantar y empaquetar el Frontend en React.
2.  **[Python](https://www.python.org/):** (Versión 3.9 o superior). Indispensable para ejecutar el backend matemático y de IA.
3.  **[Docker Desktop](https://www.docker.com/):** Obligatorio para levantar la instancia de PostgreSQL sin ensuciar tu sistema operativo con instalaciones nativas.
4.  **[Git](https://git-scm.com/):** Para clonar y manejar el control de versiones.
5.  **🚨 [OLLAMA](https://ollama.com/) (CRÍTICO PARA MODELOS LOCALES):** Ollama es el motor que nos permite correr inteligencias artificiales en nuestra propia computadora. 
    *   **Descarga e instala Ollama** desde su página web oficial.
    *   Una vez instalado, abre una terminal de tu sistema y ejecuta el comando para descargar el modelo que estamos utilizando en este proyecto:
        ```bash
        ollama run qwen2.5:3b
        ```
        *(Este paso tomará unos minutos mientras descarga los gigabytes del modelo matemático. Asegúrate de que termine exitosamente).*

---

## 🏗️ MEGA GUÍA DE INSTALACIÓN PASO A PASO

Sigue estas instrucciones rigurosamente en orden para levantar todo el ecosistema.

### PASO 1: Levantar la Base de Datos Relacional (PostgreSQL)
Abre tu terminal en la carpeta raíz del proyecto (donde se encuentra este archivo y el `docker-compose.yml`). Asegúrate de que Docker Desktop esté abierto y corriendo.
```bash
docker-compose up -d
```
*¿Qué hace esto?* Descarga la imagen de PostgreSQL 16 y la levanta en el puerto `15432` de tu máquina. Crea un volumen persistente para que no pierdas tu historial de chats si reinicias la PC.

### PASO 2: Configuración del Backend (IA y Matemáticas)
Abre una nueva terminal, navega hacia la carpeta `Backend` e instala el entorno de Python:

```bash
cd Backend

# 1. Crear entorno virtual (Para no mezclar dependencias)
python -m venv venv

# 2. Activar entorno virtual
# Si usas Windows (PowerShell/CMD):
.\venv\Scripts\activate
# Si usas Mac/Linux:
# source venv/bin/activate

# 3. Instalar TODAS las dependencias (Pulp, FastAPI, Chroma, etc.)
pip install -r requirements.txt
```

**🔑 Configuración de Variables de Entorno (.env):**
Dentro de la carpeta `Backend`, renombra o copia el archivo `.env.example` y llámalo `.env`.
Este archivo es crucial. Configúralo así:
*   `GEMINI_API_KEYS`: Coloca tus API keys de Gemini separadas por coma.
*   `GEMINI_MODEL`: `gemini-2.5-flash`
*   `USE_OLLAMA`: `True` (Esto habilitará que el sistema priorice o use Ollama localmente).
*   `OLLAMA_MODEL`: `qwen2.5:3b` (El modelo que descargaste en los requisitos).
*   `OLLAMA_BASE_URL`: `http://localhost:11434/v1` (Puerto por defecto de Ollama).

**🚀 Levantar el Servidor Backend:**
Una vez configurado el `.env` y con el entorno virtual activo:
```bash
uvicorn app.main:app --reload
```
*Si todo está bien, verás un mensaje de "Application startup complete". El backend está escuchando en el puerto 8000.*

### PASO 3: Configuración del Frontend (React + Vite)
Abre una tercera terminal y ve a la carpeta `Frontend`:

```bash
cd Frontend

# 1. Descargar todos los paquetes de Node.js (Esto creará la carpeta node_modules)
npm install

# 2. Levantar el servidor de desarrollo
npm run dev
```
*El frontend compilará velozmente gracias a Vite y estará disponible en tu navegador en `http://localhost:5173`. ¡Abre ese enlace y disfruta de la plataforma!*

---

## 🧪 Pruebas y Casos de Estudio (Archivo `Ejercicios.md`)

Para que pruebes toda la potencia de la plataforma, hemos documentado una batería de problemas exhaustiva en el archivo **`Ejercicios.md`** (Ubicado en la raíz del proyecto). 

### ¿Qué vas a encontrar en `Ejercicios.md`?
El archivo contiene ejercicios de los 6 módulos soportados, desglosados en:
1.  **Enunciado en Texto Plano:** Listo para que lo copies y se lo pegues al chat del OR Tutor.
2.  **Resultado Esperado:** La respuesta matemática calculada de forma independiente usando scripts duros (`scipy`, fuerza bruta), que te servirá como "Hoja de Respuestas" para auditar que el sistema OR Tutor no alucine y entregue el resultado matemáticamente perfecto.
3.  **Restricciones e Interpretaciones:** Notas clave de cómo interpretar las variables de holgura o la asignación.

### ¿Cómo realizar la prueba definitiva del RAG y del Recálculo?
Para validar que el RAG (ChromaDB, cuya base de datos vectorial ya hemos pusheado y está sincronizada en este repositorio en `Backend/chroma_db`) está funcionando:
1. Pega un ejercicio del `Ejercicios.md` en la interfaz web.
2. Espera a que te resuelva el problema y lo tabule.
3. Escríbele preguntas desafiantes como: *"¿Por qué tomaste esa decisión en la restricción 2?"* o *"Explícame el concepto de holgura en el resultado que me acabas de dar"*. El sistema deberá responder apelando al contexto histórico usando la base ChromaDB.
4. Finalmente, haz una prueba de recálculo: *"Excelente, ahora asume que el costo del producto aumentó a $500, recalcula la solución."*

---

## 📦 Notas del Commit (Feature: Fix / Casi Producción)

*   **ChromaDB Sincronizada:** Todos los vectores generados y la persistencia de la base de datos RAG (`Backend/chroma_db/`) han sido indexados y subidos al repositorio. Cualquiera que clone el proyecto heredará la base de memoria vectorial de los ejercicios recientes.
*   **Instrucciones de Ollama Agregadas:** Se detalló rigurosamente la necesidad de instalar el ejecutable de Ollama y el pull del modelo específico `qwen2.5:3b`.
*   **Readme Extendido:** Documentación exhaustiva con calidad de producción.
