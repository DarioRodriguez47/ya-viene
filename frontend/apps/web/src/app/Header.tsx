import { Link } from "react-router";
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
    </header>
  );
}
