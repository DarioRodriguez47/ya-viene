import { Link, NavLink } from "react-router";
import styles from "./Header.module.css";

export function Header() {
  return (
    <header className={styles.header}>
      <Link to="/" className={styles.brand}>
        Ya viene
      </Link>
      <p className={styles.disclaimer}>
        Buses simulados sobre rutas reales de Quito. Datos © OpenStreetMap contributors
      </p>
      <nav aria-label="Secciones">
        <NavLink to="/operacion" className={styles.nav}>
          Operación
        </NavLink>
      </nav>
    </header>
  );
}
