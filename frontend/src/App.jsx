import { useEffect, useState } from "react";
import { getCurrentUser, login } from "./api/orders.js";
import MerchantManagement from "./MerchantManagement.jsx";
import OrderManagement from "./OrderManagement.jsx";
import ReturnManagement from "./ReturnManagement.jsx";
import RefundManagement from "./RefundManagement.jsx";
import SupportManagement from "./SupportManagement.jsx";
import "./styles.css";

function App() {
  const [token, setToken] = useState(() => sessionStorage.getItem("accessToken"));
  const [role, setRole] = useState(null);
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [checkingSession, setCheckingSession] = useState(Boolean(token));
  const [merchantPage, setMerchantPage] = useState("orders");

  useEffect(() => {
    if (!token) return;
    let active = true;
    setCheckingSession(true);
    getCurrentUser(token)
      .then((user) => {
        if (!["platform_admin", "merchant"].includes(user.role)) {
          throw new Error("This account cannot use the application.");
        }
        if (active) setRole(user.role);
      })
      .catch((reason) => {
        if (!active) return;
        sessionStorage.removeItem("accessToken");
        setToken(null);
        setError(reason.message);
      })
      .finally(() => { if (active) setCheckingSession(false); });
    return () => { active = false; };
  }, [token]);

  async function handleLogin(event) {
    event.preventDefault();
    setError("");
    try {
      const result = await login(email, password);
      sessionStorage.setItem("accessToken", result.access_token);
      setCheckingSession(true);
      setToken(result.access_token);
      setPassword("");
    } catch (reason) {
      setError(reason.message);
    }
  }

  function signOut() {
    sessionStorage.removeItem("accessToken");
    setToken(null);
    setRole(null);
    setMerchantPage("orders");
  }

  if (token && checkingSession) {
    return <main className="login-page"><p>Checking your session…</p></main>;
  }

  if (!token) {
    return (
      <main className="login-page">
        <form className="login-card" onSubmit={handleLogin}>
          <p className="eyebrow">Post-purchase platform</p>
          <h1>Sign in</h1>
          <p className="muted">Sign in with your existing account to continue.</p>
          <label>Email<input type="email" autoComplete="username" value={email} onChange={(event) => setEmail(event.target.value)} required /></label>
          <label>Password<input type="password" autoComplete="current-password" value={password} onChange={(event) => setPassword(event.target.value)} required /></label>
          {error && <p className="message error" role="alert">{error}</p>}
          <button className="primary-button" type="submit">Sign in</button>
        </form>
      </main>
    );
  }

  // This selects the matching screen; protected API routes still enforce permissions.
  if (role === "platform_admin") return <MerchantManagement token={token} onSignOut={signOut} />;
  if (role === "merchant") {
    if (merchantPage === "support") {
      return <SupportManagement token={token} onSignOut={signOut} onOrders={() => setMerchantPage("orders")} />;
    }
    if (merchantPage === "refunds") {
      return (
        <RefundManagement
          token={token}
          onSignOut={signOut}
          onOrders={() => setMerchantPage("orders")}
          onReturns={() => setMerchantPage("returns")}
        />
      );
    }
    if (merchantPage === "returns") {
      return <ReturnManagement token={token} onSignOut={signOut} onOrders={() => setMerchantPage("orders")} onRefunds={() => setMerchantPage("refunds")} />;
    }
    return (
      <OrderManagement
        token={token}
        onSignOut={signOut}
        onReturns={() => setMerchantPage("returns")}
        onRefunds={() => setMerchantPage("refunds")}
        onSupport={() => setMerchantPage("support")}
      />
    );
  }

  return <main className="login-page"><p className="message error" role="alert">{error || "Unable to load your account."}</p></main>;
}

export default App;
