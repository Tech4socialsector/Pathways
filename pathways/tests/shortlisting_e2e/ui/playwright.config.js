// @ts-check
// Shortlisting scores end-to-end tests. See shortlisting_scores.spec.js for how to run them.
let defineConfig;
try {
	({ defineConfig } = require("@playwright/test"));
} catch {
	({ defineConfig } = require("playwright/test"));
}

module.exports = defineConfig({
	testDir: __dirname,
	timeout: 60_000,
	retries: 0,
	workers: 1, // the tests run in order on one job
	outputDir: require("path").join(require("os").tmpdir(), "pathways-shortlisting-e2e"),
	use: {
		baseURL: process.env.SS_BASE_URL || "http://127.0.0.1:8001",
		headless: process.env.SS_HEADED !== "1",
		screenshot: "only-on-failure",
		trace: "retain-on-failure",
	},
	reporter: [["list"]],
});
