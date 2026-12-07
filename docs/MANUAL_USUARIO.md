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
| **Bandeja de Emails (MailHog)** | `http://localhost:8025` | Visualización local de correos SMTP enviados por el trámite |

### 2.3 Comandos útiles (`Makefile` y Docker Compose)

| Acción | Con `make` | Sin `make` (Windows/PowerShell) |
| :--- | :--- | :--- |
| Levantar servicios | `make up` | `docker compose up -d` |
| Ver estado / healthchecks | `make status` | `docker compose ps` |
| Ver logs en vivo | `make logs` | `docker compose logs -f` |
| Precargar datos demo (5 cohortes, 22 legajos, 66 PDFs) | `make seed-demo` | `docker compose exec backend python -m src.shared.seed_demo` |
| Detener conservando datos | `make down` | `docker compose down` |
| Resetear base de datos y PDFs desde cero | `make clean` | `docker compose down -v` |

> **⚠️ Advertencia:** El comando `docker compose down -v` (o `make clean`) elimina permanentemente los volúmenes locales (`postgrado-pgdata` y `postgrado-storage`), lo que borra la base de datos y todos los archivos PDF cargados en el entorno local. Usalo únicamente si querés reiniciar la plataforma desde cero.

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

## 4. Flujo del Aspirante y Alumno (Envío y Corrección)

### 4.1 Registro, preinscripción inicial y envío (`BORRADOR → ENVIADO`)

Un aspirante puede iniciar sesión con su cuenta y usar **"Iniciar preinscripción"** desde `Mi Legajo`, o registrarse directamente desde la pantalla de Login mediante el botón **"📝 Preinscribite acá como aspirante"**:

![Acceso a preinscripción desde Login](images/01-login-aspirante.png)

El asistente de preinscripción se organiza en **4 pasos de carga + confirmación**:

#### Paso 1 — Datos personales (y creación de cuenta si es acceso público)
* Campos obligatorios: **Apellido**, **Nombre**, **DNI/Pasaporte** y **Correo Electrónico**.
* Campos opcionales: **Nacionalidad** y **Domicilio**.
* Si ingresás desde el acceso público sin sesión previa, definís una **contraseña de acceso de al menos 12 caracteres** para poder volver a entrar luego a consultar tu trámite.
* Presioná **"Continuar a Datos Académicos"** para avanzar al Paso 2.

![Paso 1 Datos Personales](images/02-preinscripcion-paso1.png)

#### Paso 2 — Datos académicos y carrera
* Completá **Título de Grado**, **Universidad de Origen** y **Año de Egreso**.
* Seleccioná la **Carrera a la que se postula** en el desplegable, que muestra únicamente las **cohortes con período de inscripción abierto**.
* Presioná **"Continuar a Documentación"** para avanzar al Paso 3.

![Paso 2 Datos Académicos](images/03-preinscripcion-paso2.png)

#### Paso 3 — Carga y validación de documentación en PDF
* **Obligatorios para enviar:** **Copia de Título Universitario (.pdf)** y **Copia de DNI (.pdf)**.
* **Opcionales:** **Certificado Analítico (.pdf)** y **Curriculum Vitae (CV) (.pdf)**.
* **Reglas de validación:**
  1. **Formato PDF auténtico:** tanto el navegador como el servidor verifican que el archivo sea un PDF real válido (no se aceptan imágenes ni otros archivos renombrados a `.pdf`).
  2. **Tamaño máximo:** **5 MB** por archivo.
  3. **Mensajes en pantalla:** los archivos válidos muestran *"Archivo listo para cargar: \<nombre\>.pdf"*; si un archivo está dañado, no es PDF real o supera los 5 MB, el formulario muestra el error en rojo de inmediato sin iniciar la carga.
* Presioná **"Generar Resumen de Legajo"** para revisar toda la solicitud.

![Paso 3 Documentación y validación PDF](images/04-preinscripcion-paso3-docs.png)

#### Paso 4 — Resumen y envío formal
* Presenta la vista consolidada de **1. Datos Personales**, **2. Perfil Académico & Postulación** y **3. Documentación Digital** (con el nombre y peso de cada PDF).
* Permite volver con **"Modificar Datos"** o confirmar con **"Confirmar y Enviar"**.
* Al confirmar, el sistema registra tu cuenta (si es acceso público), crea el legajo, sube los archivos PDF adjuntos, envía formalmente la postulación (pasando de **Borrador** a **Enviado**) y te envía un correo automático de confirmación.

![Paso 4 Resumen previo al envío](images/05-preinscripcion-paso4-resumen.png)

#### Confirmación del envío
* Se muestra la pantalla **"¡Preinscripción Registrada con Éxito!"** con el **Identificador de Trámite / Legajo**, carrera elegida y correo notificado.
* Si el alta se realizó desde el acceso público, el botón **"Iniciar Nueva Preinscripción"** (o **"← Volver al Inicio de Sesión"**) permite ingresar luego con tu email y contraseña para consultar el expediente.

![Confirmación de preinscripción enviada](images/06-preinscripcion-paso5-confirmacion.png)

> **Reglas importantes:** cada usuario puede tener un único legajo y no se permite duplicar DNI dentro de la misma cohorte. Si ocurre un fallo temporal de red durante la subida de archivos, el formulario reutiliza el legajo en curso y evita volver a subir los documentos ya guardados.

---

### 4.2 Consulta del estado en `Mi Legajo` y recepción de observaciones

Una vez autenticado como `ASPIRANTE` o `ALUMNO`, la vista **Mi Legajo** muestra:

* **Estado actual del trámite:** `Borrador`, `Enviado`, `En revisión`, `Observado`, `Aprobado`, `Completado`, `Activo`, `Vencido`, `Rechazado` o `Graduado`.
* **Número de legajo oficial** una vez aprobado (por ejemplo `26-MSIS-01-001`).
* **Motivo de observación o rechazo** destacado cuando Conducción deja comentarios.
* **Tus datos** y **Documentación presentada** (listado de PDFs adjuntos).

Cuando el Equipo de Conducción audita un legajo enviado (**"🔍 Iniciar Revisión"**) y detecta un problema, presiona **"⚠ Observar"**, escribe el motivo obligatorio y confirma con **"Guardar Observación"**:

![Modal Observar Preinscripción en Conducción](images/07-conduccion-modal-observar.png)

En ese momento el legajo pasa a **`Observado`** y el sistema envía un correo automático al aspirante (*"Observación en tu preinscripción - Sistema de Posgrado UTN FRLP"*) con el detalle indicado (inspeccionable localmente en MailHog en `http://localhost:8025`).

---

### 4.3 Corrección y reenvío de un legajo `OBSERVADO` (y continuación de `BORRADOR`)

Cuando el legajo queda en estado **Observado**, el aspirante sigue estos pasos para subsanarlo:

1. **Ver la observación en `Mi Legajo`:**
   * Al ingresar, el sistema resalta el estado **`Observado`** y muestra el recuadro **"Observación de la Secretaría:"** con el motivo exacto.
   * Al pie de la vista se habilita la tarjeta **"¿Tenés que corregir algo?"** con el botón **"Corregir y reenviar"** (cuando el legajo está en `BORRADOR`, el botón se denomina **"Completar mi legajo"**).

![Vista Mi Legajo en estado Observado](images/08-mi-legajo-observado.png)

2. **Edición de datos con identidad bloqueada:**
   * Al presionar **"Corregir y reenviar"**, el asistente se abre precargado bajo el título **"Completar mi legajo"** mostrando el banner amarillo **"Subsaná las observaciones de tu legajo"** con el texto de la observación.
   * Por seguridad, los campos vinculados a la cuenta (**Apellido, Nombre, DNI/Pasaporte y Correo Electrónico**) permanecen en **solo lectura** junto con la nota informativa correspondiente.
   * El aspirante puede modificar **Nacionalidad**, **Domicilio** y todos los datos académicos del Paso 2 (**Título de Grado**, **Universidad de Origen**, **Año de Egreso** o cambiar a otra **cohorte abierta**).

![Formulario de corrección con identidad bloqueada](images/09-correccion-datos-bloqueados.png)

3. **Reemplazo puntual o conservación de documentos PDF en el Paso 3:**
   * Cada documento ya presentado informa *"Documento actual: \<archivo\>.pdf. Si no seleccionás otro PDF, se conserva."*
   * Si el aspirante selecciona un nuevo archivo en el campo observado (por ejemplo, el título legalizado), el formulario indica *"Se reemplazará el archivo actual por: \<nuevo\>.pdf"*.
   * Los demás documentos que no se modifican se conservan automáticamente sin volver a subirse.

![Reemplazo puntual de PDF observado en Paso 3](images/10-correccion-reemplazo-pdf.png)

4. **Confirmación y reenvío (`OBSERVADO → ENVIADO`):**
   * En el Paso 4 presiona **"Confirmar y Enviar"**.
   * El sistema guarda las modificaciones realizadas, reemplaza únicamente los archivos PDF actualizados (eliminando las versiones previas sustituidas) y vuelve a enviar el trámite para revisión.
   * El legajo regresa al estado **`Enviado`**, vuelve a aparecer disponible en Conducción y al regresar con **"← Volver a Mi Legajo"** se refleja el documento actualizado.

![Mi Legajo reenviado en estado Enviado con documento actualizado](images/11-mi-legajo-reenviado.png)

---

### 4.4 Aprobación y consulta del legajo definitivo (`APROBADO`)

Una vez que el Equipo de Conducción verifica los datos y documentos reenviados y presiona **"✓ Aprobar"** (confirmando con **"✓ Confirmar Aprobación"**):

1. El sistema emite de forma automática el **número oficial de legajo** (`AA-COD-CC-NNN`, por ejemplo `26-MSIS-01-001`).
2. La cuenta del usuario se promueve automáticamente de **`ASPIRANTE`** a **`ALUMNO`**.
3. El estudiante recibe un correo de confirmación con su número de legajo y, al ingresar a **Mi Legajo**, visualiza el estado **`Aprobado`** y su identificador definitivo en el encabezado:

![Mi Legajo aprobado con número oficial y rol ALUMNO](images/12-mi-legajo-aprobado.png)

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
  * El botón **"📊 Exportar Excel"** descarga un archivo `.xlsx` con los registros correspondientes a los **filtros activos** en pantalla (`GET /api/v1/legajos/export`).
  * El archivo generado incluye encabezados en negrita, columnas autoajustadas, filtros automáticos habilitados y fecha en el nombre (`inscriptos-posgrado-YYYY-MM-DD.xlsx` o `inscriptos-cohorteAAAA-YYYY-MM-DD.xlsx`).
* **Auditoría documental (PDFs):**
  * El botón **"📄 Docs"** abre el modal con los PDFs adjuntos del legajo, permitiendo **previsualizarlos** en una pestaña o **descargarlos** de forma segura (todas las descargas requieren token JWT válido; no existen URLs públicas directas).
* **Ciclo de estados y acciones por fila:**
  1. En estado **`ENVIADO`**: hacer clic en **"🔍 Iniciar Revisión"** pasa el legajo a **`EN_REVISION`**.
  2. En estado **`EN_REVISION`**:
     * **"✓ Aprobar"** (confirma con **"✓ Confirmar Aprobación"**): valida que la cohorte tenga código de carrera y número de cohorte, emite de forma transaccional el número de legajo (`AA-COD-CC-NNN`), promueve automáticamente el usuario de `ASPIRANTE` a `ALUMNO` y envía el correo de aprobación.
     * **"⚠ Observar"** (confirma con **"Guardar Observación"**): abre un modal con **motivo obligatorio**, devuelve el legajo al aspirante para corrección (`OBSERVADO`) y envía el correo con las observaciones.
     * **"✕ Rechazar"** (confirma con **"Confirmar Rechazo"**): abre un modal con **motivo obligatorio** y cierra el legajo como `RECHAZADO`.
  * Cada transición queda registrada en la tabla `auditoria_legajos`.

### 5.2 Notificaciones por correo y ciclo de vida posterior (API Core)

El sistema emite notificaciones SMTP automáticas (visibles en desarrollo en MailHog `http://localhost:8025`) y gestiona el ciclo de vida completo del legajo:

| Evento / Transición | Disparador / Endpoint | Correo enviado |
| :--- | :--- | :--- |
| `BORRADOR / OBSERVADO → ENVIADO` | Botón **"Confirmar y Enviar"** (`POST /api/v1/legajos/{id}/enviar`) | Confirmación de preinscripción recibida |
| `EN_REVISION → OBSERVADO` | Botón **"⚠ Observar"** (`PATCH /api/v1/legajos/{id}/estado`) | Observación en tu preinscripción (con motivo) |
| `EN_REVISION → APROBADO` | Botón **"✓ Aprobar"** (`PATCH /api/v1/legajos/{id}/estado`) | Preinscripción aprobada (con N° de legajo) |
| `APROBADO → COMPLETADO → ACTIVO` | Secretaría (`PATCH /api/v1/legajos/{id}/estado`) | Transición administrativa de matriculación |
| `APROBADO / COMPLETADO → VENCIDO` | Vencimiento a 30 días (`POST /api/v1/legajos/vencimientos`) | Reserva de vacante vencida (30 días) |
| `ACTIVO → GRADUADO` | Graduación (`POST /api/v1/legajos/{id}/graduar`) | Graduación registrada |

### 5.3 Expediente de Estudiantes

Haciendo clic sobre cualquier número de legajo asignado (o ingresando a **Estudiantes**) se accede al expediente individual:

* Datos personales, académicos, estado de beca y cohorte.
* Porcentaje de completitud documental y acceso directo para visualizar/descargar cada PDF.

### 5.4 Gestión de Posgrados y Cohortes

Desde la pestaña **Posgrados** el equipo de conducción puede:

* Visualizar todas las cohortes (tanto abiertas como cerradas).
* **Crear nuevas cohortes** indicando año, carrera, tipo (`Especializacion`, `Maestria`, `Doctorado`), **código de carrera** (4 letras en mayúscula, ej. `MSIS`), **número de cohorte** (`1`–`99`) y fecha de inicio.
* **Abrir o cerrar el período de inscripción** de cada cohorte con un clic; solo las cohortes abiertas aparecen disponibles en el formulario público de preinscripción.

### 5.5 Estadísticas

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
