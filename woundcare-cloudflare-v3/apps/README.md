# Asistente clínico de heridas — piloto privado

La app puede probarse sin Docker y desplegarse con la web en Cloudflare Workers, manteniendo la API Python en un hosting administrado, PostgreSQL administrado y las imágenes en un bucket privado de Cloudflare R2. El acceso de la app se limita a un único correo y contraseña configurados por el propietario. El análisis externo por IA queda apagado por defecto, tanto en la interfaz como en la API.

La autorización de los pacientes es necesaria, pero no sustituye tus obligaciones de protección de datos. Antes de usar imágenes reales, verifica la base jurídica, el consentimiento específico para este uso, los plazos de conservación, la ubicación de los servicios y las condiciones de los proveedores según tu contexto profesional. Empieza con pocos casos y revisa que la aplicación no incluya nombres ni otros identificadores innecesarios.

## Probar localmente sin Docker

Requisitos: Python 3.11 o posterior y Node.js 20 o posterior. La prueba local usa SQLite y guarda las imágenes en `apps/api/local-photos/`.

1. Genera dos secretos aleatorios distintos para `AUTH_SECRET` y `NEXTAUTH_SECRET`, y un tercero para `API_SHARED_SECRET`. Puedes generarlos con `python -c "import secrets; print(secrets.token_urlsafe(48))"`. El valor `API_SHARED_SECRET` debe ser idéntico en la API y la web; no lo publiques ni lo subas a GitHub.

2. Genera el hash de la contraseña piloto desde `apps/api`:

   ```bash
   cd apps/api
   python make_pilot_hash.py
   ```

   Escribe una contraseña única de al menos 14 caracteres y guarda el hash que imprime. El script no guarda ni muestra la contraseña. No pongas la contraseña real directamente en el repositorio.

3. Crea y activa un entorno virtual, instala las dependencias y arranca la API. En macOS/Linux:

   ```bash
   python -m venv .venv
   source .venv/bin/activate
   pip install -r requirements.txt
   export ENV=pilot
   export DATABASE_URL='sqlite:///./woundcare.db'
   export LOCAL_STORAGE='./local-photos'
   export AI_ENABLED=false
   export AUTH_SECRET='PEGA_AQUI_EL_SECRETO_API'
   export API_SHARED_SECRET='PEGA_AQUI_EL_SECRETO_COMPARTIDO'
   export PILOT_EMAIL='tu-correo@ejemplo.com'
   export PILOT_PASSWORD_HASH='PEGA_AQUI_EL_HASH'
   uvicorn app.main:app --host 127.0.0.1 --port 8000
   ```

   En Windows PowerShell, activa el entorno con `.venv\Scripts\Activate.ps1` y asigna las variables como `$env:ENV='pilot'` antes de ejecutar `uvicorn app.main:app --host 127.0.0.1 --port 8000`. La API debe responder en `http://127.0.0.1:8000/health`.

4. En otra terminal, crea `apps/web/.env.local` (está excluido de Git) con:

   ```dotenv
   API_URL=http://127.0.0.1:8000
   API_SHARED_SECRET=EL_MISMO_SECRETO_COMPARTIDO_DE_LA_API
   NEXTAUTH_URL=http://localhost:3000
   NEXTAUTH_SECRET=EL_SECRETO_DE_SESION_WEB
   ```

   Luego ejecuta:

   ```bash
   cd apps/web
   npm install
   npm run dev
   ```

5. Abre `http://localhost:3000` e inicia sesión con el correo y la contraseña cuyo hash configuraste. Crea pacientes con códigos no identificativos, registra el consentimiento antes de subir fotos y realiza las valoraciones. La opción de IA no enviará las imágenes a proveedores externos mientras `AI_ENABLED=false`.

## Despliegue privado desde GitHub

El repositorio debe mantenerse privado. El flujo completo no es solo Pages: la web Next.js usa Workers/OpenNext, pero FastAPI sigue siendo una API Python que necesita un servicio de ejecución y una base de datos persistente. La web ya incluye la configuración inicial de OpenNext (`apps/web/wrangler.jsonc`, `open-next.config.ts`) y se comprobó que genera el Worker y arranca el preview local. Cloudflare recomienda OpenNext como ruta de mantenimiento para apps Next.js existentes; su guía actual también recomienda evaluar vinext para aplicaciones nuevas. [OpenNext en Cloudflare](https://developers.cloudflare.com/workers/framework-guides/web-apps/opennext/) [Next.js en Cloudflare](https://developers.cloudflare.com/workers/framework-guides/web-apps/nextjs/)

1. Sube el proyecto a un repositorio privado de GitHub. No incluyas `.env.local`, contraseñas, hashes de contraseña, claves de R2, base de datos ni fotos.
2. Despliega `apps/api` como servicio Python en un proveedor administrado. En Render, por ejemplo, configura la raíz del servicio como `apps/api`, el comando de instalación como `pip install -r requirements.txt` y el de inicio como `uvicorn app.main:app --host 0.0.0.0 --port $PORT`. Añade PostgreSQL administrado y define su URL como `DATABASE_URL`. [Guía de FastAPI en Render](https://render.com/docs/deploy-fastapi)
3. En la API configura `ENV=pilot`, `AUTH_SECRET`, `API_SHARED_SECRET`, `PILOT_EMAIL`, `PILOT_PASSWORD_HASH`, `AI_ENABLED=false` y `DATABASE_URL`. `API_SHARED_SECRET` debe ser un valor aleatorio largo que también configurarás como secreto en Cloudflare Workers. Mantén `/health` disponible para health checks. La API devuelve 403 a las rutas `/api/v1/` si no recibe la clave interna correcta y oculta la documentación OpenAPI fuera de `ENV=dev`.
4. Crea un bucket R2 privado. Configura en la API `R2_ENDPOINT`, `R2_ACCESS_KEY_ID`, `R2_SECRET_ACCESS_KEY` y `R2_BUCKET`. La integración usa el API compatible con S3 y boto3. No habilites acceso público al bucket. [Guía boto3 para R2](https://developers.cloudflare.com/r2/examples/aws/boto3/)
5. En Cloudflare, crea un **Worker conectado a Git** mediante Workers Builds; no crees un proyecto de Pages estático. Configura la raíz como `apps/web` si esa carpeta cuelga directamente de la raíz de GitHub (o `woundcare/apps/web` si el repositorio contiene la carpeta contenedora). En **Build command** usa `npx opennextjs-cloudflare build`. En **Deploy command** (si aparece en **Advanced settings**) usa `npx wrangler deploy`; Wrangler también genera este como valor predeterminado. El preview puede quedarse como `npx wrangler preview`. No uses `wrangler pages deploy`, `next export` ni un directorio de salida estática. Configura los secrets/variables de runtime del Worker: `API_URL` con la URL HTTPS de la API, `API_SHARED_SECRET`, `NEXTAUTH_URL` con la URL pública del Worker y `NEXTAUTH_SECRET` con un secreto web diferente al secreto de la API. Los secretos de runtime no son lo mismo que las variables disponibles solo durante el build. [Configuración de Workers Builds](https://developers.cloudflare.com/workers/ci-cd/builds/configuration/).
6. Antes de utilizar datos reales, comprueba que: una sesión cerrada no ve páginas ni fotos; un intento directo a `/api/v1/` sin la clave interna da 403; un correo o contraseña incorrectos no entra; la API y la web usan HTTPS; el bucket R2 no es público; y `AI_ENABLED` sigue en `false`. Añade además una política Cloudflare Access que limite el Worker a tu identidad si tu configuración de dominio/Access lo permite. No compartas el enlace ni credenciales.

Los servicios cloud pueden tener coste y el plan gratuito puede tener límites o suspender servicios inactivos. No se han creado recursos en tus cuentas ni se ha realizado un despliegue por ti.

## Alcance y límites

La contraseña se verifica en la API contra un hash PBKDF2-SHA256; el repositorio no contiene una cuenta ni una contraseña predeterminadas. Se aplican ocho intentos fallidos por IP/correo en una ventana de diez minutos en el proceso API, y la clave interna limita las rutas privadas al Worker. Para una sola persona esto sirve como barrera inicial, pero no sustituye una protección anti-abuso gestionada, una política de acceso en el perímetro, ni una revisión de seguridad independiente.

La API crea las tablas automáticamente al arrancar. El proyecto aún no incorpora migraciones ni un procedimiento probado de copias de seguridad/restauración. Antes de usarlo de forma continuada, configura backups automáticos de PostgreSQL y R2, prueba la restauración y define cómo eliminar un paciente, sus fotos y sus informes. Usa identificadores como `P-001` en vez de nombres; retirar el nombre no convierte por sí solo una fotografía o un expediente clínico en anónimo.

El análisis IA está bloqueado por defecto en servidor y no aparece como acción disponible en la interfaz. Si más adelante se decide activarlo con `AI_ENABLED=true`, primero revisa el proveedor, su región, contrato de tratamiento y qué imagen/datos recibe. La IA nunca sustituye la valoración clínica profesional.

---
## Despliegue en Cloudflare (Workers Builds)
El repositorio debe tener esta estructura en la raíz: `apps/`, `README.md`, `.gitignore` (sin carpeta extra por encima).
- Directorio raíz: / (vacío)
- Comando de compilación: cd apps/web && npm ci && npx opennextjs-cloudflare build
- Comando de despliegue: cd apps/web && npx wrangler deploy
- Secretos del Worker: API_URL, API_SHARED_SECRET, NEXTAUTH_URL, NEXTAUTH_SECRET
