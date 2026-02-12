import Link from "next/link";

export default function NotFound() {
  return (
    <div style={{
      display: "flex",
      flexDirection: "column",
      alignItems: "center",
      justifyContent: "center",
      minHeight: "100vh",
      fontFamily: "system-ui",
      background: "#0f0f12",
      color: "#e4e4e7",
      padding: "2rem",
    }}>
      <h1 style={{ fontSize: "1.5rem", marginBottom: "0.5rem" }}>Page not found</h1>
      <p style={{ color: "#a1a1aa", marginBottom: "1.5rem" }}>
        The page you’re looking for doesn’t exist.
      </p>
      <Link
        href="/"
        style={{
          color: "#22d3ee",
          textDecoration: "none",
          fontWeight: 600,
        }}
      >
        ← Go to Research Assistant
      </Link>
    </div>
  );
}
