import { useEffect, useState } from "react";

const apiBaseUrl = import.meta.env.VITE_API_BASE_URL || "http://localhost:8000";

function App() {
  const [apiStatus, setApiStatus] = useState("Checking backend…");

  useEffect(() => {
    const controller = new AbortController();

    fetch(`${apiBaseUrl}/health`, { signal: controller.signal })
      .then((response) => {
        if (!response.ok) {
          throw new Error("Health check failed");
        }
        return response.json();
      })
      .then((result) => setApiStatus(`Backend status: ${result.status}`))
      .catch((error) => {
        if (error.name !== "AbortError") {
          setApiStatus("Backend is not reachable yet.");
        }
      });

    return () => controller.abort();
  }, []);

  return (
    <main className="page">
      <section className="card" aria-labelledby="page-title">
        <p className="eyebrow">Application foundation</p>
        <h1 id="page-title">Post-Purchase Management Platform</h1>
        <p className="description">
          The frontend checks the API health endpoint. Project features will be
          added by their owners.
        </p>
        <p className="api-status" role="status">
          {apiStatus}
        </p>
      </section>
    </main>
  );
}

export default App;
