import strings from "@/lib/strings.uz";
import styles from "./QuestionNav.module.css";

// Grid of question numbers. answered: array of booleans by index.
export default function QuestionNav({ current, answered, onSelect }) {
  return (
    <nav aria-label={strings.attempt.nav}>
      <ol className={styles.grid}>
        {answered.map((isAnswered, index) => {
          const classes = [styles.cell, isAnswered ? styles.answered : "", index === current ? styles.current : ""]
            .filter(Boolean)
            .join(" ");
          return (
            <li key={index}>
              <button
                type="button"
                className={classes}
                onClick={() => onSelect(index)}
                aria-current={index === current ? "step" : undefined}
                aria-label={strings.attempt.navItem(index + 1, isAnswered)}
              >
                {index + 1}
              </button>
            </li>
          );
        })}
      </ol>
    </nav>
  );
}
