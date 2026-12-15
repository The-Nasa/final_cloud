# Modelo de Datos — `auth-service` (`auth_db`)

## Tabla `users`

| Columna | Tipo SQL | Restricciones | Descripción |
| :--- | :--- | :--- | :--- |
| `id` | `VARCHAR(36)` | `PRIMARY KEY` | UUID v4 del usuario |
| `full_name` | `VARCHAR(140)` | `NOT NULL` | Nombre completo |
| `email` | `VARCHAR(160)` | `UNIQUE NOT NULL INDEX` | Correo electrónico normalizado |
| `phone` | `VARCHAR(32)` | `NOT NULL` | Teléfono de contacto |
| `document_id` | `VARCHAR(24)` | `NOT NULL` | DNI / Carnet / Pasaporte |
| `password_hash` | `VARCHAR(255)` | `NOT NULL` | Hash `bcrypt` de la contraseña |
| `role` | `VARCHAR(20)` | `NOT NULL DEFAULT 'buyer'` | Rol: `buyer`, `agent`, `admin` |
| `is_active` | `BOOLEAN` | `NOT NULL DEFAULT TRUE` | Estado activo de la cuenta |
| `created_at` | `TIMESTAMP` | `NOT NULL` | Fecha UTC de creación |
