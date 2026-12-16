import resolve from "@rollup/plugin-node-resolve";
import typescript from "@rollup/plugin-typescript";

export default {
  input: "src/fingerprinted-card.ts",
  output: {
    file: "../custom_components/fingerprinted/www/fingerprinted-card.js",
    format: "es",
  },
  plugins: [resolve(), typescript()],
};
