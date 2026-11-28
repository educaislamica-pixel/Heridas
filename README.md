# Asistente clínico de heridas — MVP de pruebas

Este repositorio se puede ejecutar localmente **sin Docker**. La configuración preparada para Cloudflare es un punto de partida técnico, no una aplicación clínica lista para producción. Úsala exclusivamente con datos ficticios hasta sustituir el inicio de sesión de desarrollo por autenticación real y completar las medidas de seguridad, privacidad, auditoría, copias de seguridad y revisión regulatoria que correspondan.

## Ejecutar en local sin Docker

Requisitos: Python 3.11 o posterior y Node.js 20 o posterior.

1. Abre una terminal en `apps/api` e instala las dependencias:

   ```bash
   cd apps/api
   python -m venv .venv
   # macOS/Linux
   source .venv/bin/activate
   # Windows PowerShell: .venv\Scripts\Activate.ps1
   pip install -r requirements.txt
   ```

2. Configura y arranca la API en esa terminal. SQLite y el almacenamiento de fotos local se usan automáticamente:

   ```bash
   # macOS/Linux
   export ENV=dev
   export AUTH_SECRET='secreto-local-largo-y-aleatorio'
   # Windows PowerShell
   $env:ENV='dev'
   $env:AUTH_SECRET='secreto-local-largo-y-aleatorio'
   uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
   ```

   La API estará en `http://127.0.0.1:8000`; su comprobación es `http://127.0.0.1:8000/health`. La base de datos `woundcare.db` y las fotos `local-photos/` se crean bajo `apps/api`.

3. En otra terminal, desde `apps/web`, instala dependencias y crea `.env.local` con estos valores:

   ```dotenv
   API_URL=http://127.0.0.1:8000
   NEXTAUTH_URL=http://localhost:3000
   NEXTAUTH_SECRET=secreto-largo-para-la-sesion-web
   AUTH_SECRET=secreto-largo-distinto-para-los-tokens-api
   ```

   Usa secretos aleatorios distintos para `NEXTAUTH_SECRET` y `AUTH_SECRET`; este último debe coincidir con el configurado en la API. En PowerShell, configura las mismas variables antes de arrancar cada proceso. Después:

   ```bash
   npm install
   npm run dev
   ```

4. Abre `http://localhost:3000` e inicia sesión con `dev@local`. En modo `ENV=dev`, la API crea un usuario de prueba para cualquier correo que se escriba. **No expongas este modo a Internet ni lo uses con datos reales.**

## Despliegue preparado para Cloudflare

La carpeta `apps/web` incluye configuración inicial de OpenNext para empaquetar Next.js como Cloudflare Worker (`wrangler.jsonc`, `open-next.config.ts` y scripts `preview`/`deploy`). La API conserva Python/FastAPI y puede ejecutarse en un hosting Python administrado; la base de datos debe ser PostgreSQL administrado y las fotos pueden usar un bucket R2 privado. No se necesita Docker en tu ordenador.

La documentación actual de Cloudflare ofrece OpenNext como ruta para mantener una app Next.js existente, aunque recomienda evaluar vinext para proyectos nuevos. La compatibilidad concreta debe comprobarse con este proyecto y sus dependencias antes de publicar. [Guía de OpenNext para Workers](https://developers.cloudflare.com/workers/framework-guides/web-apps/opennext/) [Guía actual de Next.js en Cloudflare](https://developers.cloudflare.com/workers/framework-guides/web-apps/nextjs/)

Para un despliegue posterior, la secuencia prevista es:

1. Publicar el repositorio privado en GitHub.
2. Desplegar `apps/api` como servicio Python con comando `uvicorn app.main:app --host 0.0.0.0 --port $PORT`, y conectar PostgreSQL mediante `DATABASE_URL`. La API normaliza URLs `postgres://`/`postgresql://` al driver psycopg. Render documenta este tipo de despliegue FastAPI sin que tengas que administrar contenedores. [Guía de FastAPI en Render](https://render.com/docs/deploy-fastapi)
3. Crear un bucket R2 **privado** y una clave S3 de alcance mínimo. Configurar en el entorno de la API `R2_ENDPOINT`, `R2_ACCESS_KEY_ID`, `R2_SECRET_ACCESS_KEY` y `R2_BUCKET`. Esta integración usa boto3 contra la API compatible con S3 de R2. [Guía de boto3 para R2](https://developers.cloudflare.com/r2/examples/aws/boto3/)
4. Configurar los secretos `API_URL`, `NEXTAUTH_URL` y `NEXTAUTH_SECRET` en Cloudflare Workers, y `AUTH_SECRET` en la API. `API_URL` apunta a la URL HTTPS de la API. Usa secretos aleatorios; el secreto de sesión web y el secreto que firma tokens API son independientes.
5. Ejecutar `npm run preview` desde `apps/web` y probar el flujo completo con datos ficticios antes de cualquier publicación.

No he dejado configurado un despliegue automático ni he creado recursos en cuentas externas. Los servicios administrados y el almacenamiento pueden tener costes según el proveedor y el plan.

## Bloqueo de seguridad que impide usarlo aún en producción

El login actual llama al endpoint `/auth/dev-login`, que solo responde si `ENV=dev`; cualquiera que conozca o adivine un correo puede obtener una sesión de desarrollo. En otro entorno el endpoint se desactiva, pero **la aplicación todavía no dispone de un método de login de producción**, así que simplemente desplegar la web y la API no crea un acceso seguro ni funcional. Antes de habilitar el despliegue para usuarios hay que integrar un proveedor de identidad real, retirar el login de desarrollo de producción y probar autorización, aislamiento entre usuarios, recuperación de cuenta y registro de auditoría.

El código también crea tablas automáticamente al arrancar y no tiene un flujo de migraciones operativas ni un procedimiento de backups/restauración comprobado. Las fotos e información de salud son datos especialmente sensibles. Hasta resolver esos puntos y revisar consentimiento, retención, residencia de datos, contratos de tratamiento y normativa aplicable, usa exclusivamente pacientes y fotografías ficticios.

## Almacenamiento de fotos

En local, los archivos se guardan en `apps/api/local-photos/`. Para R2, configura todas las variables `R2_*` indicadas arriba. Si no se configura R2 ni `AZURE_STORAGE_CONNECTION_STRING`, el almacenamiento es local y efímero en muchos servicios cloud; no despliegues así esperando persistencia.

## Lo que se mantiene

Se conserva el stack y el modelo de datos originales: Next.js, NextAuth, FastAPI, SQLAlchemy, PostgreSQL cuando se configura y generación de PDF en Python. Se añade SQLite solo como valor predeterminado cómodo para pruebas locales, soporte opcional para Cloudflare R2 y la configuración de empaquetado de Cloudflare Workers.
