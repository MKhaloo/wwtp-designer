const stroke = "currentColor";

export function UnitIcon({ type }: { type: string }) {
  const common = { width: 16, height: 16, viewBox: "0 0 24 24", fill: "none", stroke, strokeWidth: 1.8 };
  switch (type) {
    case "screen":
      return (
        <svg {...common}>
          <path d="M4 6h16M4 12h16M4 18h16" />
        </svg>
      );
    case "grit":
      return (
        <svg {...common}>
          <circle cx="8" cy="14" r="2" />
          <circle cx="14" cy="16" r="1.5" />
          <path d="M4 8h16v10H4z" />
        </svg>
      );
    case "aeration":
      return (
        <svg {...common}>
          <path d="M6 18c2-6 4-10 6-10s4 4 6 10" />
          <circle cx="8" cy="8" r="1.2" />
          <circle cx="12" cy="6" r="1.2" />
          <circle cx="16" cy="8" r="1.2" />
        </svg>
      );
    case "secondary_clarifier":
    case "primary_clarifier":
      return (
        <svg {...common}>
          <ellipse cx="12" cy="12" rx="8" ry="5" />
          <path d="M12 7v10" />
        </svg>
      );
    case "ras":
    case "pump":
      return (
        <svg {...common}>
          <circle cx="12" cy="12" r="5" />
          <path d="M12 7v10M7 12h10" />
        </svg>
      );
    case "disinfection":
      return (
        <svg {...common}>
          <path d="M12 4v16M8 8l8 8M16 8l-8 8" />
        </svg>
      );
    case "manhole":
      return (
        <svg {...common}>
          <circle cx="12" cy="12" r="7" />
          <circle cx="12" cy="12" r="2.5" />
        </svg>
      );
    case "pipe":
      return (
        <svg {...common}>
          <path d="M3 12h18M6 9v6M18 9v6" />
        </svg>
      );
    case "outfall":
      return (
        <svg {...common}>
          <path d="M4 8h10l6 4-6 4H4z" />
        </svg>
      );
    case "lift_station":
      return (
        <svg {...common}>
          <rect x="6" y="8" width="12" height="10" rx="2" />
          <path d="M12 4v4M9 14h6" />
        </svg>
      );
    default:
      return (
        <svg {...common}>
          <rect x="5" y="5" width="14" height="14" rx="3" />
        </svg>
      );
  }
}
