@startuml

title Propuesta B - Flujo agéntico de desarrollo y revisión

skinparam backgroundColor #FFFFFF
skinparam defaultFontName "Segoe UI"
skinparam roundcorner 12
skinparam shadowing false

skinparam rectangle {
BorderThickness 1.5
}

skinparam rectangle<<human>> {
BackgroundColor #E6F4EA
BorderColor #5C9E78
FontColor #1E4620
}

skinparam rectangle<<agent>> {
BackgroundColor #EAE8FB
BorderColor #7C73C0
FontColor #282157
}

skinparam rectangle<<artifact>> {
BackgroundColor #EFECE6
BorderColor #8E8A82
FontColor #3B3936
}

' ---------- 1. Planificación ----------
together {
rectangle "<b>UI / mockups</b>\nPantallas y campos" as ui <<human>>
rectangle "<b>Historias y reglas</b>\nCriterios en Gherkin" as hist <<human>> #E6F4EA;line:D9822B;line.bold
rectangle "<b>Contratos OpenAPI</b>\nY arquitectura del backend" as api <<human>>
}

rectangle "<b>Agente planificador</b>\nDescompone en tareas y dependencias" as plan <<agent>> #EAE8FB;line:D9822B;line.bold

ui --> plan
hist --> plan
api --> plan

together {
rectangle "<b>Backlog en tracker</b>\nIssues enlazados a criterios" as backlog <<artifact>> #EFECE6;line:D9822B;line.bold
rectangle "<b>progress.md por agente</b>\nMemoria de sesión en git" as prog <<artifact>> #EFECE6;line:D9822B;line.bold
}

plan --> backlog
plan --> prog

rectangle "<b>Aprobación de especificación (Persona)</b>\nNegocio + Dev" as spec_ok <<human>> #E6F4EA;line:D9822B;line.bold
backlog --> spec_ok
spec_ok ..> plan : ajustes

' ---------- 2. Desarrollo ----------
rectangle "<b>Orquestador</b>\nAsigna tareas listas" as orq <<agent>> #EAE8FB;line:D9822B;line.bold
spec_ok --> orq
prog --> orq

rectangle "Ejecución en paralelo (worktrees aislados)" as par #FAFAFA;line.dashed;line:CCCCCC {
rectangle "<b>Agente Frontend</b>\nPantallas contra mockups" as fe <<agent>> #EAE8FB;line:D9822B;line.bold
rectangle "<b>Agentes Backend y Mobile</b>\nContra contrato y specs" as bff <<agent>> #EAE8FB;line:D9822B;line.bold
}

orq --> fe
orq --> bff

' ---------- 3. Revisión ----------
rectangle "<b>PR con chequeos básicos</b>\nDiff, lint, tipos y unit tests" as pr <<artifact>> #EFECE6;line:D9822B;line.bold
par --> pr
pr ..> orq : falla build/lint: reintento

rectangle "<b>Revisión Dev (Persona)</b>\nRevisa código, aprueba o pide cambios" as dev_rev <<human>>
pr --> dev_rev
dev_rev ..> orq : comentarios / ajustes

' ---------- 4. Mejora continua ----------
rectangle "<b>Métricas de desarrollo</b>\nReintentos, tiempo de PR, tokens y retrabajo" as kpi <<artifact>> #EFECE6;line:D9822B;line.bold
rectangle "<b>Mejora continua (Persona)</b>\nRetro sobre errores frecuentes" as mej <<human>> #E6F4EA;line:D9822B;line.bold
rectangle "<b>Configuración de agentes</b>\nCLAUDE.md, reglas y skills" as conf <<artifact>> #EFECE6;line:D9822B;line.bold

par ..> kpi
dev_rev ..> kpi
kpi --> mej
mej --> conf
conf ..> par : afina instrucciones

legend bottom left
|= Color |= Actor / Elemento |
| <#E6F4EA> | Lo hace una persona |
| <#EAE8FB> | Agente de IA |
| <#EFECE6> | Archivo o verificación automática |
| <color:#D9822B>Borde naranja</color> | Nuevo o modificado respecto al flujo actual |
endlegend

@enduml
