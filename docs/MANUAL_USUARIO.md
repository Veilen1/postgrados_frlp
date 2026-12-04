# Manual de Usuario — Sistema de Gestión Académica de Posgrado (SGAP)

**Cátedra Desarrollo de Software · UTN FRLP · 2026**

Este manual describe la instalación local, los roles de usuario y los flujos operativos principales del **Sistema de Gestión Académica de Posgrado (SGAP)** de la Universidad Tecnológica Nacional — Facultad Regional La Plata.

---

## 1. Requisitos previos

Para ejecutar el sistema localmente solo se requiere:

* **Git**
* **Docker Engine / Docker Desktop** con Docker Compose v2 (o **Podman** con `docker-compose`)
* **Navegador web moderno** (Chrome, Firefox o Edge)
* *(Opcional)* `make` para utilizar los atajos del [`Makefile`](../Makefile)

---

## 2. Instalación y puesta en marcha

### 2.1 Primer inicio

```bash
# 1. Clonar el repositorio e ingresar al proyecto
git clone https://github.com/Veilen1/postgrados_frlp.git
cd postgrados_frlp

# 2. Crear el archivo de variables de entorno local (solo la primera vez)
cp .env.example .env

# 3. Construir imágenes y levantar PostgreSQL 16 + FastAPI + React/Vite
docker compose up -d --build

# 4. Verificar que los contenedores estén saludables (healthy)
docker compose ps
```

Al iniciarse:
* **PostgreSQL 16** inicializa el esquema base y carga los usuarios y la cohorte inicial definidos en [`docker/database/init.sql`](../docker/database/init.sql).
* **FastAPI** ejecuta automáticamente `alembic upgrade head` para aplicar las migraciones pendientes.

### 2.2 URLs de acceso local

| Servicio | URL | Uso |
| :--- | :--- | :--- |
| **Aplicación Web (Frontend)** | `http://localhost:3000` | Interfaz principal para todos los roles |
| **Documentación API (Swagger)** | `http://localhost:8000/api/docs` | Exploración y prueba de endpoints REST |
| **Healthcheck Backend** | `http://localhost:8000/api/v1/health` | Verificación de estado de API y base de datos |

### 2.3 Comandos útiles (`Makefile` y Docker Compose)

| Acción | Con `make` | Sin `make` (Windows/PowerShell) |
| :--- | :--- | :--- |
| Levantar servicios | `make up` | `docker compose up -d` |
| Ver estado / healthchecks | `make status` | `docker compose ps` |
| Ver logs en vivo | `make logs` | `docker compose logs -f` |
| Precargar datos demo (5 cohortes, 22 legajos, 66 PDFs) | `make seed-demo` | `docker compose exec backend python -m src.shared.seed_demo` |
| Detener conservando datos | `make down` | `docker compose down` |
| Resetear base de datos y PDFs desde cero | `make clean` | `docker compose down -v` |

> **Nota para Linux con Podman y SELinux (ej. Fedora):** habilitá el socket con `systemctl --user enable --now podman.socket`. Si aparecen errores de permisos al montar volúmenes, aplicá el contexto SELinux indicado en el [`README.md`](../README.md).

---

## 3. Roles y credenciales de acceso

El sistema implementa **Control de Acceso Basado en Roles (RBAC)** tanto en la interfaz web como en cada endpoint del backend (ver [`docs/ARQUITECTURA_RBAC.md`](ARQUITECTURA_RBAC.md)).

### 3.1 Roles del sistema

| Rol | Quién lo usa | Permisos principales |
| :--- | :--- | :--- |
| **`ASPIRANTE`** | Postulante en proceso de admisión | Crear y editar su propio legajo (en `BORRADOR` u `OBSERVADO`), subir/reemplazar sus PDFs, enviarlo a revisión y consultar `Mi Legajo`. |
| **`ALUMNO`** | Estudiante admitido y matriculado | Consultar su legajo aprobado, número de legajo oficial (`AA-COD-CC-NNN`) y documentación validada. *(Promoción automática al aprobarse el legajo).* |
| **`DOCENTE`** | Cuerpo académico | Acceso exclusivo al Panel Docente (maqueta UI con control RBAC activo). |
| **`ADMIN_POSGRADO`** | Secretaría / Conducción de Posgrado | Auditar legajos y PDFs, aprobar/observar/rechazar postulaciones, exportar listado a Excel (`.xlsx`), consultar expedientes, gestionar cohortes y ver estadísticas. |
| **`SUPERADMIN`** | Administración técnica | Mismos permisos operativos que `ADMIN_POSGRADO` más administración global. |

### 3.2 Cuentas iniciales de prueba (Seed)

Cargadas automáticamente al crear la base de datos:

| Rol | Email | Contraseña |
| :--- | :--- | :--- |
| **Administrador de Posgrado** | `admin@posgrado.frlp.utn.edu.ar` | `Admin123!` |
| **Aspirante demo** | `aspirante.demo@posgrado.frlp.utn.edu.ar` | `Aspirante123!` |
| **Docente demo** | `docente.demo@posgrado.frlp.utn.edu.ar` | `Docente123!` |

*(Si se ejecuta `make seed-demo`, todos los aspirantes/alumnos precargados utilizan la contraseña `DemoUser123!`).*

---

## 4. Flujo del Aspirante y Alumno

### 4.1 Registro y preinscripción inicial

Un aspirante puede iniciar sesión con su cuenta o registrarse directamente desde la pantalla de Login mediante el botón **"Preinscribite acá como aspirante"**.

El asistente de preinscripción se organiza en **4 pasos**:

1. **Paso 1 — Datos personales (y cuenta, si es acceso público):**
   * Nombre, apellido, correo electrónico, DNI/Pasaporte, nacionalidad y domicilio.
   * Si es un registro nuevo, define una contraseña de al menos **12 caracteres**.
2. **Paso 2 — Datos académicos y carrera:**
   * Título de grado, universidad de origen, año de egreso y selección de una **cohorte con período de inscripción abierto**.
   * Opcionalmente puede indicar solicitud de beca y porcentaje/tipo.
3. **Paso 3 — Carga de documentación en PDF:**
   * **Obligatorios para enviar:** Copia de **Título Universitario** (`TITULO_GRADO`) y Copia de **DNI** (`DNI`).
   * **Opcionales:** Certificado Analítico (`ANALITICO`) y Curriculum Vitae (`CV`).
   * **Reglas de validación:** únicamente archivos **PDF válidos** (verificados por extensión, tipo MIME y firma binaria real `%PDF` tanto en navegador como en servidor) y peso máximo de **5 MB** por archivo.
4. **Paso 4 — Resumen y envío:**
   * Muestra el resumen completo antes de confirmar.
   * Al presionar **"Confirmar y Enviar Preinscripción"**, el sistema crea el legajo, sube los PDFs adjuntos y envía el legajo (`BORRADOR → ENVIADO`).

> **Reglas importantes:** cada usuario puede tener un único legajo y no se permite duplicar DNI dentro de la misma cohorte.

### 4.2 Consulta del estado en `Mi Legajo`

Una vez autenticado como `ASPIRANTE` o `ALUMNO`, la vista **Mi Legajo** muestra:

* Estado actual del trámite (`Borrador`, `Enviado`, `En revisión`, `Observado`, `Aprobado`, `Rechazado`).
* Número de legajo oficial asignado una vez aprobado (formato `AA-COD-CC-NNN`, por ejemplo `26-MSIS-01-001`).
* Motivo de observación o rechazo en caso de que Conducción haya dejado comentarios.
* Listado de datos registrados y documentos PDF adjuntos.

### 4.3 Corrección y reenvío de un legajo `OBSERVADO`

Si el Equipo de Conducción marca el legajo como **Observado**:

1. El aspirante ingresa a **Mi Legajo**, donde verá resaltado el motivo indicado por Conducción.
2. Presiona **"Corregir y reenviar legajo"** (habilitado únicamente en estados `BORRADOR` u `OBSERVADO`).
3. El formulario se abre precargado con los datos existentes:
   * Los campos de identidad (**DNI, nombre, apellido y correo**) permanecen **bloqueados** por seguridad.
   * El aspirante puede corregir datos académicos (título, universidad, año de egreso, domicilio, nacionalidad o cohorte abierta).
   * En el Paso 3 puede conservar los PDFs ya cargados o adjuntar un nuevo PDF para reemplazar el documento observado (el sistema elimina la versión previa y sube la nueva).
4. Al confirmar en el Paso 4, el legajo vuelve al estado **`ENVIADO`** para una nueva revisión por parte de Conducción.

---

## 5. Flujo del Equipo de Conducción (`ADMIN_POSGRADO` / `SUPERADMIN`)

Al iniciar sesión con una cuenta de Conducción se despliega el panel lateral con **4 secciones**:

### 5.1 Gestión de Inscripciones

Permite visualizar, filtrar, auditar y exportar todas las postulaciones registradas:

* **Búsqueda y filtros:**
  * Buscador por **nombre/apellido, DNI o número de legajo** (insensible a mayúsculas y tildes).
  * Filtro por **Posgrado** y filtro por **Estado**.
  * Botón **Resetear** para limpiar filtros.
* **Exportación a Excel (`.xlsx`):**
  * El botón **"Exportar Excel"** descarga un archivo `.xlsx` con los registros correspondientes a los **filtros activos** en pantalla (`GET /api/v1/legajos/export`).
  * El archivo generado incluye encabezados en negrita, columnas autoajustadas, filtros automáticos habilitados y fecha en el nombre (`inscriptos-posgrado-YYYY-MM-DD.xlsx` o `inscriptos-cohorteAAAA-YYYY-MM-DD.xlsx`).
* **Auditoría documental (PDFs):**
  * El botón **"Ver Docs"** abre el modal con los PDFs adjuntos del legajo, permitiendo **previsualizarlos** en una pestaña o **descargarlos** de forma segura (todas las descargas requieren token JWT válido; no existen URLs públicas directas).
* **Ciclo de estados y acciones por fila:**
  1. En estado **`ENVIADO`**: hacer clic en **"Iniciar Revisión"** pasa el legajo a **`EN_REVISION`**.
  2. En estado **`EN_REVISION`**:
     * **"Aprobar"**: valida que la cohorte tenga código de carrera y número de cohorte, emite de forma transaccional el número de legajo (`AA-COD-CC-NNN`) y promueve automáticamente el usuario de `ASPIRANTE` a `ALUMNO`.
     * **"Observar"**: abre un modal con **motivo obligatorio** y devuelve el legajo al aspirante para corrección (`OBSERVADO`).
     * **"Rechazar"**: abre un modal con **motivo obligatorio** y cierra el legajo como `RECHAZADO`.
  * Cada transición queda registrada en la tabla `auditoria_legajos`.

### 5.2 Expediente de Estudiantes

Haciendo clic sobre cualquier número de legajo asignado (o ingresando a **Estudiantes**) se accede al expediente individual:

* Datos personales, académicos, estado de beca y cohorte.
* Porcentaje de completitud documental y acceso directo para visualizar/descargar cada PDF.

### 5.3 Gestión de Posgrados y Cohortes

Desde la pestaña **Posgrados** el equipo de conducción puede:

* Visualizar todas las cohortes (tanto abiertas como cerradas).
* **Crear nuevas cohortes** indicando año, carrera, tipo (`Especializacion`, `Maestria`, `Doctorado`), **código de carrera** (4 letras en mayúscula, ej. `MSIS`), **número de cohorte** (`1`–`99`) y fecha de inicio.
* **Abrir o cerrar el período de inscripción** de cada cohorte con un clic; solo las cohortes abiertas aparecen disponibles en el formulario público de preinscripción.

### 5.4 Estadísticas

La pestaña **Estadísticas** calcula en tiempo real sobre la API:

* Total de inscriptos, cohortes activas, tasa de aprobación, legajos en revisión/observados/rechazados y solicitudes de beca.
* Distribución gráfica de demanda por carrera de posgrado.

---

## 6. Flujo del Docente (`DOCENTE`)

Al iniciar sesión con rol `DOCENTE`, el sistema restringe la navegación exclusivamente al **Panel Docente** (maqueta de interfaz para asistencia y calificaciones protegida por RBAC). Un usuario con rol `DOCENTE` no tiene acceso al Panel de Conducción, exportación Excel ni legajos de aspirantes.

---

## 7. Solución de problemas frecuentes

| Problema | Causa probable | Cómo resolverlo |
| :--- | :--- | :--- |
| *"No se pudo conectar con el servidor de Posgrado"* | El backend está detenido o faltan aplicar migraciones tras actualizar la rama. | Ejecutar `docker compose up -d --build` y comprobar `docker compose ps` y `http://localhost:8000/api/v1/health`. |
| Error al adjuntar PDF en Paso 3 | El archivo supera `5 MB` o no es un PDF real (por ejemplo, un archivo renombrado a `.pdf`). | Exportar o guardar el documento en formato PDF válido de hasta `5 MB`. |
| Error al aprobar legajo indicando falta de identificador de cohorte | La cohorte no tiene `codigo_carrera` o `numero_cohorte` configurados. | Configurar los datos de la cohorte en **Posgrados** o crear una cohorte completa antes de aprobar. |
| Sesión expirada (`401`) | El token JWT venció o fue limpiado. | Iniciar sesión nuevamente desde `http://localhost:3000`. |
| Se desea volver a una base de datos limpia | Quedaron pruebas anteriores cargadas en los volúmenes de Docker. | Ejecutar `make clean && docker compose up -d --build` (y opcionalmente `make seed-demo`). |
