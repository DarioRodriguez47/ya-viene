import { Link, useMatch } from "react-router";
import styles from "./Header.module.css";

export function Header() {
  const onOperations = useMatch("/operacion") !== null;

  return (
    <header className={styles.header}>
      <Link to="/" className={styles.brand}>
        Ya viene
      </Link>
      <nav aria-label="Secciones" className={styles.nav}>
        <Link to={onOperations ? "/" : "/operacion"} className={styles.link}>
          {onOperations ? "Ver las líneas" : "Operación"}
        </Link>
      </nav>
      <p className={styles.disclaimer}>
        Buses simulados sobre rutas reales de Quito. Datos © OpenStreetMap contributors
      </p>
    </header>
  );
}
