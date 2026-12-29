import reactHooks from "eslint-plugin-react-hooks";
import { baseConfig } from "../../eslint.base.js";

export default [...baseConfig, { ignores: [".expo/**"] }, reactHooks.configs.flat.recommended];
