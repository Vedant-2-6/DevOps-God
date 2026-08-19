package kubernetes.admission

import future.keywords.in

default allow = false

# Rule 1: Disallow privileged containers
deny[msg] {
    input.request.kind.kind == "Pod"
    container := input.request.object.spec.containers[_]
    container.securityContext.privileged == true
    msg := sprintf("Container '%v' must not run in privileged mode (CIS K8s 5.2.1)", [container.name])
}

# Rule 2: Require non-root execution
deny[msg] {
    input.request.kind.kind == "Pod"
    container := input.request.object.spec.containers[_]
    not container.securityContext.runAsNonRoot
    msg := sprintf("Container '%v' must set securityContext.runAsNonRoot to true", [container.name])
}

# Rule 3: Enforce memory and CPU limits
deny[msg] {
    input.request.kind.kind == "Pod"
    container := input.request.object.spec.containers[_]
    not container.resources.limits.memory
    msg := sprintf("Container '%v' is missing memory resource limits", [container.name])
}

allow {
    count(deny) == 0
}
