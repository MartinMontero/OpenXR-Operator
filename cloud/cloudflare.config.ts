import { bindings, defineConfig } from "cf/config";
import * as entrypoint from "./src/index.ts" with { type: "cf-worker" };

export default defineConfig({
	worker: {
		name: "openxr-operator",
		compatibilityDate: "2026-11-30",
		entrypoint,
		assets: {
			htmlHandling: "auto-trailing-slash",
			notFoundHandling: "404-page",
			runWorkerFirst: true,
		},
		observability: {
			enabled: true,
			redactQueryString: true,
			logs: { enabled: true, headSamplingRate: 1 },
			traces: { enabled: true, headSamplingRate: 0.01 },
		},
		env: {
			ASSETS: bindings.assets(),
			REPOSITORY_URL: bindings.text(
				"https://github.com/MartinMontero/OpenXR-Operator",
			),
		},
	},
});
