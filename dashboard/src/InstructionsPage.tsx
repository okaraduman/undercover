import type { Instructions } from "./api";
import { Unreachable } from "./parts";
import { usePolling } from "./usePolling";

export function InstructionsPage() {
  const { data, failed } = usePolling<Instructions>("/api/instructions", null);

  return (
    <>
      <div>
        <h1>Agent instructions</h1>
        <p className="muted">
          Read only. The UnderCover Agent works every claim from this text,
          which ends with the policy wording.
        </p>
      </div>
      {failed && <Unreachable />}
      {data && (
        <section className="panel">
          <pre className="prose">{data.instructions}</pre>
        </section>
      )}
    </>
  );
}
