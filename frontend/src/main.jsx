import React, { useEffect, useState } from "react";
import { createRoot } from "react-dom/client";
import "./style.css";

const config = window.APP_CONFIG || {};
const redirectUri = `${window.location.origin}/`;

function getToken() {
  const callback = new URLSearchParams(window.location.hash.slice(1));
  const receivedToken = callback.get("id_token");
  if (receivedToken) {
    sessionStorage.setItem("id_token", receivedToken);
    window.history.replaceState(null, "", "/");
    return receivedToken;
  }
  return sessionStorage.getItem("id_token");
}

function App() {
  const [token, setToken] = useState(getToken);
  const [todos, setTodos] = useState([]);
  const [title, setTitle] = useState("");
  const [message, setMessage] = useState("");

  function signIn() {
    const url = new URL(`https://${config.cognitoDomain}/login`);
    url.search = new URLSearchParams({
      client_id: config.clientId,
      response_type: "token",
      scope: "openid email",
      redirect_uri: redirectUri,
    });
    window.location.assign(url);
  }

  function signOut() {
    sessionStorage.clear();
    const url = new URL(`https://${config.cognitoDomain}/logout`);
    url.search = new URLSearchParams({
      client_id: config.clientId,
      logout_uri: redirectUri,
    });
    window.location.assign(url);
  }

  async function api(path, options = {}) {
    const response = await fetch(`/api/todos${path}`, {
      ...options,
      headers: {
        Authorization: token,
        "x-api-key": config.apiKey,
        "Content-Type": "application/json",
        ...options.headers,
      },
    });

    if (response.status === 401) {
      sessionStorage.removeItem("id_token");
      setToken(null);
      throw new Error("Your session expired. Please sign in again.");
    }

    if (response.status === 403) {
      throw new Error("Request blocked by the API key or WAF.");
    }

    const result = response.status === 204 ? null : await response.json();
    if (!response.ok) {
      throw new Error(result?.error || `Request failed (${response.status}).`);
    }
    return result;
  }

  async function loadTodos() {
    const items = await api("");
    setTodos(items.sort((left, right) => left.createdAt - right.createdAt));
  }

  useEffect(() => {
    if (!token) return;
    loadTodos().catch((error) => setMessage(error.message));
  }, [token]);

  async function addTodo(event) {
    event.preventDefault();
    const value = title.trim();
    if (!value) return;
    try {
      await api("", { method: "POST", body: JSON.stringify({ title: value }) });
      setTitle("");
      setMessage("");
      await loadTodos();
    } catch (error) {
      setMessage(error.message);
    }
  }

  async function updateTodo(todoId, status) {
    try {
      await api(`/${encodeURIComponent(todoId)}`, {
        method: "PUT",
        body: JSON.stringify({ status }),
      });
      setMessage("");
      await loadTodos();
    } catch (error) {
      setMessage(error.message);
    }
  }

  async function deleteTodo(todoId) {
    try {
      await api(`/${encodeURIComponent(todoId)}`, { method: "DELETE" });
      setMessage("");
      await loadTodos();
    } catch (error) {
      setMessage(error.message);
    }
  }

  return (
    <main className="page">
      <header className="topbar">
        <div>
          <p className="eyebrow">SERVERLESS · AWS</p>
          <h1>My todos</h1>
          <p className="subtitle">A simple task list, secured with Amazon Cognito.</p>
        </div>
        {token ? (
          <button className="button secondary" onClick={signOut}>Sign out</button>
        ) : (
          <button className="button primary" onClick={signIn}>Sign in / Sign up</button>
        )}
      </header>

      {message && <p className="message" role="alert">{message}</p>}

      {token ? (
        <section className="panel" aria-label="Todo list">
          <form className="add-form" onSubmit={addTodo}>
            <label className="visually-hidden" htmlFor="todo-title">New task</label>
            <input
              id="todo-title"
              maxLength={200}
              onChange={(event) => setTitle(event.target.value)}
              placeholder="What needs to be done?"
              value={title}
            />
            <button className="button primary" type="submit">Add task</button>
          </form>

          {todos.length ? (
            <ul className="todo-list">
              {todos.map((todo) => (
                <li className="todo-item" key={todo.todoId}>
                  <label className={todo.status === "done" ? "todo-title done" : "todo-title"}>
                    <input
                      checked={todo.status === "done"}
                      onChange={(event) => updateTodo(todo.todoId, event.target.checked ? "done" : "open")}
                      type="checkbox"
                    />
                    <span>{todo.title}</span>
                  </label>
                  <button
                    aria-label={`Delete ${todo.title}`}
                    className="button delete"
                    onClick={() => deleteTodo(todo.todoId)}
                    type="button"
                  >
                    Delete
                  </button>
                </li>
              ))}
            </ul>
          ) : (
            <p className="empty">No tasks yet. Add one above to get started.</p>
          )}
        </section>
      ) : (
        <section className="welcome panel">
          <div className="welcome-icon" aria-hidden="true">✓</div>
          <h2>Your tasks, in one place.</h2>
          <p>Sign in securely to create and manage your personal todo list.</p>
          <button className="button primary" onClick={signIn}>Continue with Cognito</button>
        </section>
      )}
      <footer>Protected by Amazon Cognito · API Gateway · AWS WAF</footer>
    </main>
  );
}

createRoot(document.getElementById("root")).render(
  <React.StrictMode>
    <App />
  </React.StrictMode>,
);
