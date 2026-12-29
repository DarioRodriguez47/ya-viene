import { Route, Routes } from "react-router";
import { OperationsPage } from "../features/operations/OperationsPage";
import { Header } from "./Header";
import { LinePage } from "./LinePage";
import styles from "./App.module.css";

export function App() {
  return (
    <div className={styles.page}>
      <Header />
      <Routes>
        <Route path="/" element={<LinePage />} />
        <Route path="/linea/:lineId" element={<LinePage />} />
        <Route path="/operacion" element={<OperationsPage />} />
        <Route path="*" element={<LinePage />} />
      </Routes>
    </div>
  );
}
