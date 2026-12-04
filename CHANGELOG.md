# Changelog — Sistema de  Posgrado

Todos los cambios notables de este proyecto se documentan en este archivo.

Formato basado en [Keep a Changelog](https://keepachangelog.com/es/1.0.0/).  
Este proyecto sigue [Versionado Semántico](https://semver.org/lang/es/).

---

## [Unreleased]

> Los cambios que están en `develop` pero no en un release van acá.

### Added
- Estructura inicial del repositorio
- Documentación base: SRS, PRD, BFD, Arquitectura, Cronograma
- Emails reales del trámite (confirmación, observación, aprobación, vencimiento y graduación) con plantillas y SMTP/MailHog.
- Vencimiento automático de reservas de vacante a los 30 días (`POST /api/v1/legajos/vencimientos`).
- Graduación de legajos activos (`POST /api/v1/legajos/{legajo_id}/graduar`) y fechas de completado/graduación.
- Servicio MailHog en Docker Compose para desarrollo.
- Cobertura del módulo de email en el pipeline de CI.

### Changed
- Workflow de legajo: `APROBADO → COMPLETADO → ACTIVO`, con auditoría de cada transición.
- Documentación de endpoints y puesta en marcha actualizada.

---

## [v0.1.0-alpha] — Sprint 0 (esperado 15/05/2026)

### Added
- Autenticación JWT básica (login/logout)
- Modelo de base de datos inicial con migraciones
- Docker Compose funcional para ambiente de desarrollo
- Pipeline de CI/CD base en GitHub Actions (lint + test + build)

---

## Historial de versiones planificadas

| Versión | Fecha planificada | Descripción |
|---------|:-----------------:|------------|
| v0.1.0-alpha | 15/05/2026 | Auth + DB + Docker |
| v0.5.0-beta | 31/07/2026 | Core completo |
| v0.8.0-rc | 11/09/2026 | Core + Módulo especializado |
| v1.0.0 | 23/10/2026 | Sistema completo + docs |
