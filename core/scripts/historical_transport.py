# Source: external_generation.py SHA256 166ad41a8675c2c9e000d8f0944d6092b5b8edf5b4957b4968e8b67f220ccdba
# EOS is provided by the current model. Other transport semantics inherited.
from datetime import datetime,timezone
def now():return datetime.now(timezone.utc).isoformat()
def check(ok,message):
    if not ok: raise ValueError(message)

def same_sampling(actual, requested):
    a, b = dict(actual), dict(requested)
    a_stop, b_stop = a.pop("stop_token_ids", None), b.pop("stop_token_ids", None)
    return isinstance(a_stop, list) and isinstance(b_stop, list) and set(a_stop) == set(b_stop) and a == b

def generate_many(self, requests):
    effective = {}
    for row in requests:
        kwargs = dict(row["sampling_params"])
        kwargs["output_kind"] = self.RequestOutputKind.FINAL_ONLY
        params = self.SamplingParams(**kwargs)
        params.update_from_generation_config(self.generation_config_fields, self.eos_token_id)
        observed = {key:getattr(params, key) for key in kwargs}
        observed["output_kind"] = observed["output_kind"].name
        check(same_sampling(observed, row["sampling_params"]), "EFFECTIVE_SAMPLING_DRIFT")
        effective[row["slot_id"]] = observed
        self.engine.add_request(row["slot_id"], {"prompt_token_ids":row["prompt_token_ids"]}, params)
    self.runtime["batch_submission"] = dict(all_submitted_before_first_step=True, slot_ids_in_submission_order=[row["slot_id"] for row in requests])
    while self.engine.has_unfinished_requests():
        for output in self.engine.step():
            if output.finished:
                check(len(output.outputs) == 1, "N1_CONTRACT_VIOLATED")
                completion = output.outputs[0]
                yield output.request_id, dict(prompt_token_ids=list(output.prompt_token_ids), completion_token_ids=list(completion.token_ids),
                     completion_text=completion.text, finish_reason=completion.finish_reason, stop_reason=completion.stop_reason,
                     sampling_params_effective=effective[output.request_id], finished_utc=now())
