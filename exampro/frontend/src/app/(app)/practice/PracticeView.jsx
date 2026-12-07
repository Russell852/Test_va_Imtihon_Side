"use client";

import { useEffect, useState } from "react";
import { useAuth } from "@/components/AuthProvider/AuthProvider";
import strings from "@/lib/strings.uz";
import ExamsSection from "../exams/ExamsSection";
import ProblemsSection from "../problems/ProblemsSection";
import TestsSection from "../tests/TestsSection";
import styles from "./practice.module.css";

const m = strings.practice;
const DIFFICULTIES = ["easy", "medium", "hard"];

// Mashg'ulotlar: exams first, then a search/filter bar for C++ problems and tests below it.
export default function PracticeView() {
  const { user } = useAuth();
  const isTeacher = user.role === "teacher";
  const [query, setQuery] = useState("");
  const [search, setSearch] = useState("");
  const [difficulty, setDifficulty] = useState("");

  // The server searches after a short pause in typing, not on every key.
  useEffect(() => {
    const id = setTimeout(() => setSearch(query.trim()), 350);
    return () => clearTimeout(id);
  }, [query]);

  // /practice#problems etc.: the sections exist only after the session check, so scroll here.
  useEffect(() => {
    const id = window.location.hash.slice(1);
    if (id) document.getElementById(id)?.scrollIntoView();
  }, []);

  function clear() {
    setQuery("");
    setSearch("");
    setDifficulty("");
  }

  return (
    <div className={styles.page}>
      <header className={styles.header}>
        <div>
          <span className="path-label">{strings.paths.practice}</span>
          <h1 className={styles.title}>{m.title}</h1>
          <p className={styles.subtitle}>{isTeacher ? m.teacherSubtitle : m.studentSubtitle}</p>
        </div>
      </header>

      <ExamsSection />

      <form className={styles.filters} role="search" aria-label={m.filterLabel} onSubmit={(e) => e.preventDefault()}>
        <label className={styles.searchField}>
          <span className="sr-only">{m.searchLabel}</span>
          <svg className={styles.searchIcon} viewBox="0 0 24 24" aria-hidden="true">
            <circle cx="11" cy="11" r="7" />
            <path d="m20 20-4-4" />
          </svg>
          <input
            type="search"
            className={styles.searchInput}
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder={m.searchPlaceholder}
            maxLength={200}
          />
        </label>
        <label className={styles.selectField}>
          <span className="sr-only">{m.difficultyLabel}</span>
          <select className={styles.select} value={difficulty} onChange={(e) => setDifficulty(e.target.value)}>
            <option value="">{m.allDifficulties}</option>
            {DIFFICULTIES.map((d) => (
              <option key={d} value={d}>
                {strings.difficulty[d]}
              </option>
            ))}
          </select>
        </label>
        {(query || difficulty) && (
          <button type="button" className={styles.clear} onClick={clear}>
            {m.clear}
          </button>
        )}
      </form>

      <ProblemsSection q={search} difficulty={difficulty} />
      <TestsSection q={search} difficulty={difficulty} />
    </div>
  );
}
