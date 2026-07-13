# OR TUTOR

OR Tutor es una plataforma integral de aprendizaje y resolución de problemas para Investigación de Operaciones (Operations Research). Combina un motor matemático preciso con un asistente inteligente basado en LLMs y RAG (Retrieval-Augmented Generation) para guiar al estudiante paso a paso.

## 🚀 Características Principales

*   **Motor Matemático Robusto:** Resuelve problemas de Programación Lineal (LP), Modelo de Transporte, Redes (Ruta Más Corta), Programación Lineal Entera (Mochila), Programación Dinámica e Inventarios (EOQ).
*   **Asistente Inteligente (LLM):** Integración con Google Gemini (y soporte para modelos locales vía Ollama) para interpretar enunciados en lenguaje natural y explicar los resultados.
*   **Memoria de Contexto (RAG):** Utiliza ChromaDB para recordar las interacciones y el contexto del problema, permitiendo realizar preguntas conceptuales sobre la solución ("¿Por qué esta variable tiene holgura?", "¿Qué significa este precio sombra?").
*   **Recálculo Dinámico:** Capacidad de entender variaciones en un problema ya resuelto y recalcular la solución sin tener que plantear todo desde cero.
*   **Interfaz Moderna:** Frontend construido con React, Vite y Tailwind CSS, ofreciendo una experiencia de usuario fluida e interactiva.

---

## 🛠️ Tecnologías Utilizadas

*   **Frontend:** React 18, Vite, Tailwind CSS, Radix UI, Recharts.
*   **Backend:** Python 3, FastAPI, SQLModel, PostgreSQL, ChromaDB, PuLP, NetworkX, SciPy.
*   **Infraestructura / BD:** Docker (PostgreSQL).

---

## ⚙️ Requisitos Previos

Antes de comenzar, asegúrate de tener instalado:
*   [Node.js](https://nodejs.org/) (v18 o superior)
*   [Python](https://www.python.org/) (v3.9 o superior)
*   [Docker Desktop](https://www.docker.com/) (Para levantar la base de datos PostgreSQL)
*   [Git](https://git-scm.com/)

---

## 🏗️ Guía de Instalación y Ejecución

Sigue estos pasos para levantar el entorno de desarrollo local completo:

### 1. Levantar la Base de Datos (PostgreSQL)
En la raíz del proyecto, asegúrate de que Docker esté corriendo y ejecuta:
```bash
docker-compose up -d
```
Esto levantará una instancia de PostgreSQL en el puerto `15432` con los datos persistidos en un volumen de Docker.

### 2. Configuración del Backend (FastAPI)
Abre una nueva terminal, ve a la carpeta `Backend` y configura el entorno virtual de Python:

```bash
cd Backend
# Crear entorno virtual
python -m venv venv

# Activar entorno (Windows)
.\venv\Scripts\activate
# Activar entorno (Mac/Linux)
# source venv/bin/activate

# Instalar dependencias
pip install -r requirements.txt
```

**Variables de Entorno:**
Crea un archivo `.env` en la carpeta `Backend` basándote en el `.env.example`. Debes configurar al menos:
*   Tus API Keys de Gemini (`GEMINI_API_KEYS`).
*   Variables de conexión a Ollama (si deseas usar modelos locales, opcional).

**Ejecutar el servidor:**
```bash
uvicorn app.main:app --reload
```
El backend estará disponible en `http://localhost:8000`.

### 3. Configuración del Frontend (React + Vite)
Abre otra terminal y ve a la carpeta `Frontend`:

```bash
cd Frontend

# Instalar dependencias
npm install

# Levantar el servidor de desarrollo
npm run dev
```
El frontend estará disponible normalmente en `http://localhost:5173`.

---

## 🧪 Pruebas y Validación

El sistema incluye una serie de casos de uso preparados para validar la precisión del motor matemático y la inteligencia del LLM. 

*   Revisa el archivo `Ejercicios.md` en la raíz para ver los problemas matemáticos y sus respuestas esperadas.
*   Para una guía exhaustiva de cómo probar la memoria (RAG) y los recálculos en cada módulo, dirígete a la guía de pruebas generada previamente en tus artefactos o pregúntale directamente al asistente.

## 👥 Lo que hemos construido (Feature: Fix / Casi Producción)

En esta iteración hemos consolidado:
1. Estabilización de los algoritmos de resolución (Pulp, Scipy, NetworkX).
2. Mejora del flujo RAG con ChromaDB para la persistencia del contexto del usuario.
3. Integración múltiple de LLMs (Gemini / Ollama).
4. Limpieza del repositorio y preparación de la base de datos Postgres mediante Docker.
5. Elaboración de guías de prueba sistemáticas.
