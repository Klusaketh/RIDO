import { PageHeader } from "../components/ui";
import { PHOTOS } from "../components/vehicles";

/** Attribution required by the Creative Commons licences of the vehicle photos. */
export default function Credits() {
  return (
    <div>
      <PageHeader title="Photo credits" subtitle="Vehicle photos come from Wikimedia Commons. They were resized and cropped to fit; each photo keeps its original licence." />
      <div className="card">
        <ul className="credit-list">
          {PHOTOS.map((p) => (
            <li key={p.file}>
              <b>{p.name}</b>
              <div className="muted"><a className="link" href={p.page} target="_blank" rel="noreferrer">{p.title}</a> by {p.author || "unknown author"},{" "}
                {p.license_url ? <a className="link" href={p.license_url} target="_blank" rel="noreferrer">{p.license}</a> : p.license}</div>
            </li>
          ))}
        </ul>
      </div>
    </div>
  );
}
