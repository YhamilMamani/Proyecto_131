# 🎓 Plataforma de Trámites Académicos — MySQL + XAMPP

## 📁 Estructura del Proyecto

```
tramites_mysql/
├── database/
│   └── tramites_academicos.sql  ← Importar en phpMyAdmin
├── backend/
│   ├── app.py                   ← API REST Flask
│   └── requirements.txt
└── frontend/
    └── index.html               ← Interfaz web
```

---

## ⚙️ Paso a Paso para ejecutar

### PASO 1 — Iniciar XAMPP
1. Abre **XAMPP Control Panel**
2. Inicia **Apache** y **MySQL** (botón Start)

### PASO 2 — Crear la base de datos en phpMyAdmin
1. Abre el navegador y ve a: `http://localhost/phpmyadmin`
2. Haz clic en **Importar** (pestaña superior)
3. Selecciona el archivo: `database/tramites_academicos.sql`
4. Haz clic en **Continuar**
5. ✅ Se creará la base de datos `tramites_academicos` con sus 3 tablas

### PASO 3 — Instalar dependencias Python
Abre una terminal (cmd o PowerShell) en la carpeta `backend/`:

```bash
pip install -r requirements.txt
```

### PASO 4 — Ejecutar Flask
```bash
python app.py
```

Verás: `Running on http://127.0.0.1:5000`

### PASO 5 — Abrir el Frontend
Abre `frontend/index.html` en tu navegador.  
(Recomendado: usar **Live Server** de VS Code)

---

## 🔐 Usuarios de Prueba

| Rol        | Correo                    | Contraseña |
|------------|---------------------------|------------|
| Admin      | admin@universidad.edu     | admin123   |
| Estudiante | juan@estudiante.edu       | juan123    |

> Los usuarios se crean automáticamente al ejecutar `python app.py`

---

## 🗄️ Tablas en la Base de Datos

| Tabla             | Descripción                          |
|-------------------|--------------------------------------|
| `usuarios`        | Estudiantes y administradores        |
| `tipos_solicitud` | Categorías de trámites               |
| `solicitudes`     | Trámites (FK a las 2 tablas)         |

---

## 🌐 Endpoints API

| Método | Ruta | Auth | Descripción |
|--------|------|------|-------------|
| POST | `/api/auth/registro` | ❌ | Registrar usuario |
| POST | `/api/auth/login` | ❌ | Login → devuelve JWT |
| GET | `/api/tipos` | ❌ | Listar tipos de trámite |
| GET | `/api/solicitudes` | ✅ JWT | Listar solicitudes |
| POST | `/api/solicitudes` | ✅ JWT | Crear solicitud |
| PUT | `/api/solicitudes/<id>` | ✅ JWT | Actualizar |
| DELETE | `/api/solicitudes/<id>` | ✅ JWT | Eliminar |
| GET | `/api/consultas/resumen` | ✅ JWT | Estadísticas |
| GET | `/api/consultas/frecuentes` | ✅ JWT (admin) | Estudiantes frecuentes |

---

## ⚠️ Si tu XAMPP usa contraseña en MySQL

Edita esta línea en `backend/app.py`:

```python
DB_PASSWORD = ''   # ← pon tu contraseña aquí
```
