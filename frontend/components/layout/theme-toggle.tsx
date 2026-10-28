"use client";

import React, { useEffect, useState } from "react";
import { Moon, Sun } from "lucide-react";
import { IconButton } from "@/components/ui/icon-button";

export function ThemeToggle({ className }: { className?: string }) {
  const [theme, setTheme] = useState<"dark" | "light">("dark");
  const [mounted, setMounted] = useState(false);

  useEffect(() => {
    setMounted(true);
    const saved = localStorage.getItem("wuxia_theme") as "dark" | "light" | null;
    if (saved) {
      setTheme(saved);
      document.documentElement.setAttribute("data-theme", saved);
    } else {
      const prefersDark = window.matchMedia("(prefers-color-scheme: dark)").matches;
      const initial = prefersDark ? "dark" : "light";
      setTheme(initial);
      document.documentElement.setAttribute("data-theme", initial);
    }
  }, []);

  const toggleTheme = () => {
    const next = theme === "dark" ? "light" : "dark";
    setTheme(next);
    localStorage.setItem("wuxia_theme", next);
    document.documentElement.setAttribute("data-theme", next);
  };

  if (!mounted) {
    return (
      <IconButton
        label="Toggle theme"
        icon={<Moon className="h-4 w-4" />}
        intent="ghost"
        className={`border-[var(--border-subtle)] text-[var(--text-muted)] ${className || ""}`}
      />
    );
  }

  return (
    <IconButton
      label={theme === "dark" ? "Switch to Light Mode" : "Switch to Dark Mode"}
      tooltip={theme === "dark" ? "Switch to Light Mode" : "Switch to Dark Mode"}
      icon={theme === "dark" ? <Sun className="h-4 w-4 text-[var(--gold)]" /> : <Moon className="h-4 w-4 text-[var(--jade)]" />}
      intent="ghost"
      onClick={toggleTheme}
      className={`border-[var(--border-subtle)] bg-[var(--surface)] text-[var(--text-secondary)] hover:border-[var(--jade)] hover:text-[var(--jade)] active:scale-95 transition-all ${className || ""}`}
    />
  );
}
