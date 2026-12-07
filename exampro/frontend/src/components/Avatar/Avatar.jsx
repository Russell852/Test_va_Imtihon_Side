import Icon from "@/components/Icon/Icon";
import styles from "./Avatar.module.css";

// Profile picture, or the first letter of the name (a person icon while there is no name).
// Decorative: the name is always shown next to it.
export default function Avatar({ name = "", src = null, className = "" }) {
  const initial = name.trim().charAt(0).toUpperCase();
  return (
    <span className={`${styles.avatar} ${className}`.trim()} aria-hidden="true">
      {src ? (
        // A data URL from our own API: next/image would add nothing here.
        // eslint-disable-next-line @next/next/no-img-element
        <img className={styles.img} src={src} alt="" />
      ) : (
        initial || <Icon name="user" className={styles.icon} />
      )}
    </span>
  );
}
