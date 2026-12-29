# Ya viene, app móvil

Expo (SDK 58) con expo-router. Los buses son simulados sobre rutas reales de Quito.

## Uso

```sh
cd frontend
pnpm install
EXPO_PUBLIC_API_URL=http://192.168.1.10:8080 pnpm --filter @yaviene/mobile start
```

`EXPO_PUBLIC_API_URL` es el proxy de entrada (el que sirve `/api`). En un teléfono debe ser la
dirección de tu equipo en la red local, no `localhost`. Sin la variable se usa
`http://localhost:8080`. Con un servidor `http://` sirve Expo Go o una compilación de desarrollo;
una compilación de publicación exige `https://`.

## Verificación

```sh
pnpm --filter @yaviene/mobile test
pnpm --filter @yaviene/mobile typecheck
pnpm --filter @yaviene/mobile lint
cd apps/mobile && npx expo-doctor && npx expo export --platform web
```

**La app no se ha probado en un teléfono real ni en un emulador.** Las pantallas se revisaron con
la exportación web en un navegador sin interfaz y el comportamiento con pruebas de Jest. Quedan por
comprobar en un dispositivo: el permiso de ubicación nativo, el paso a segundo plano, TalkBack y
VoiceOver, y el texto grande del sistema.

La exportación web solo sirve para revisar pantallas: llama a `EXPO_PUBLIC_API_URL` y el navegador
exige que sea el mismo origen que la página.

## Sin conexión

El teléfono guarda las paradas elegidas, la última red recibida y el último estado de cada línea.
Al abrir sin señal se muestran las llegadas que aún no vencieron y la hora de esos datos.
