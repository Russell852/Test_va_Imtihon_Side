import styles from "./Card.module.css";

// brackets: coral / muted corner brackets for the main cards of a page (global .corner-brackets).
export default function Card({ as: Tag = "section", brackets = false, className = "", children, ...rest }) {
  const classes = [styles.card, brackets ? "corner-brackets" : "", className].filter(Boolean).join(" ");
  return (
    <Tag className={classes} {...rest}>
      {children}
    </Tag>
  );
}
