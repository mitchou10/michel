# michat

![Version: 0.1.0](https://img.shields.io/badge/Version-0.1.0-informational?style=flat-square) ![Type: application](https://img.shields.io/badge/Type-application-informational?style=flat-square) ![AppVersion: 0.1.0](https://img.shields.io/badge/AppVersion-0.1.0-informational?style=flat-square)

A Helm chart to deploy Michat

## Requirements

| Repository | Name | Version |
|------------|------|---------|
| https://qdrant.github.io/qdrant-helm | qdrant(qdrant) | 1.14.0 |
| https://this-is-tobi.github.io/helm-charts | cnpg(cnpg-cluster) | 1.0.3 |

## Values

### Extras

| Key | Type | Default | Description |
|-----|------|---------|-------------|
| extraObjects | list | `[]` | Add extra specs dynamically to this chart. |

### Global

| Key | Type | Default | Description |
|-----|------|---------|-------------|
| global.env | object | `{}` | Map of environment variables to inject into backend and frontend containers. |
| global.secrets | object | `{}` | Map of environment variables to inject into backend and frontend containers. |

### App

| Key | Type | Default | Description |
|-----|------|---------|-------------|
| michat.affinity | object | `{}` | Affinity used for app pod. |
| michat.autoscaling.enabled | bool | `false` | Enable Horizontal Pod Autoscaler ([HPA]) for the app. |
| michat.autoscaling.maxReplicas | int | `3` | Maximum number of replicas for the app [HPA]. |
| michat.autoscaling.minReplicas | int | `1` | Minimum number of replicas for the app [HPA]. |
| michat.autoscaling.targetCPUUtilizationPercentage | int | `80` | Average CPU utilization percentage for the app [HPA]. |
| michat.autoscaling.targetMemoryUtilizationPercentage | int | `80` | Average memory utilization percentage for the app [HPA]. |
| michat.container.args | list | `[]` | app container command args. |
| michat.container.command | list | `[]` | app container command. |
| michat.container.port | int | `8080` | app container port. |
| michat.container.securityContext | object | `{}` | Toggle and define container-level security context. |
| michat.env | object | `{}` | app container env variables, it will be injected into a configmap and loaded into the container. |
| michat.envFrom | list | `[]` | app container env variables loaded from configmap or secret reference. |
| michat.extraContainers | list | `[]` | Extra containers to add to the app pod as sidecars. |
| michat.healthcheckPath | string | `"/"` | app container healthcheck endpoint. |
| michat.hostAliases | list | `[]` | Host aliases that will be injected at pod-level into /etc/hosts. |
| michat.image.pullPolicy | string | `"IfNotPresent"` | Image pull policy for the app. |
| michat.image.repository | string | `"ghcr.io/IA-Generation/michat"` | Repository to use for the app. |
| michat.image.tag | string | `""` | Tag to use for the app. Overrides the image tag whose default is the chart appVersion. |
| michat.imagePullSecrets | list | `[]` | Image credentials configuration. |
| michat.ingress.annotations | object | `{}` | Additional ingress annotations. |
| michat.ingress.className | string | `""` | Defines which ingress controller will implement the resource. |
| michat.ingress.enabled | bool | `false` | Whether or not ingress should be enabled. |
| michat.ingress.hosts[0].backend.portNumber | string | `nil` | Port used by the backend service linked to the host record. |
| michat.ingress.hosts[0].backend.serviceName | string | `""` | Name of the backend service linked to the host record. |
| michat.ingress.hosts[0].name | string | `"domain.local"` | Name of the host record. |
| michat.ingress.hosts[0].path | string | `"/"` | Path of the host record to manage routing. |
| michat.ingress.hosts[0].pathType | string | `"Prefix"` | Path type of the host record. |
| michat.ingress.labels | object | `{}` | Additional ingress labels. |
| michat.ingress.tls | list | `[]` | Enable TLS configuration. |
| michat.initContainers | list | `[]` | Init containers to add to the app pod. |
| michat.livenessProbe.enabled | bool | `true` | Whether or not enable the probe. |
| michat.livenessProbe.failureThreshold | int | `3` | Minimum consecutive failures for the probe to be considered failed after having succeeded. |
| michat.livenessProbe.initialDelaySeconds | int | `30` | Number of seconds after the container has started before probe is initiated. |
| michat.livenessProbe.periodSeconds | int | `30` | How often (in seconds) to perform the probe. |
| michat.livenessProbe.successThreshold | int | `1` | Minimum consecutive successes for the probe to be considered successful after having failed. |
| michat.livenessProbe.timeoutSeconds | int | `5` | Number of seconds after which the probe times out. |
| michat.metrics.enabled | bool | `false` | Deploy metrics service. |
| michat.metrics.service.annotations | object | `{}` | Metrics service annotations. |
| michat.metrics.service.labels | object | `{}` | Metrics service labels. |
| michat.metrics.service.port | int | `8080` | Metrics service port. |
| michat.metrics.service.targetPort | int | `8080` | Metrics service target port. |
| michat.metrics.serviceMonitor.annotations | object | `{}` | Prometheus ServiceMonitor annotations. |
| michat.metrics.serviceMonitor.enabled | bool | `false` | Enable a prometheus ServiceMonitor. |
| michat.metrics.serviceMonitor.endpoints[0].basicAuth.password | string | `""` | The secret in the service monitor namespace that contains the password for authentication. |
| michat.metrics.serviceMonitor.endpoints[0].basicAuth.username | string | `""` | The secret in the service monitor namespace that contains the username for authentication. |
| michat.metrics.serviceMonitor.endpoints[0].bearerTokenSecret.key | string | `""` | Secret key to mount to read bearer token for scraping targets. The secret needs to be in the same namespace as the service monitor and accessible by the Prometheus Operator. |
| michat.metrics.serviceMonitor.endpoints[0].bearerTokenSecret.name | string | `""` | Secret name to mount to read bearer token for scraping targets. The secret needs to be in the same namespace as the service monitor and accessible by the Prometheus Operator. |
| michat.metrics.serviceMonitor.endpoints[0].honorLabels | bool | `false` | When true, honorLabels preserves the metric’s labels when they collide with the target’s labels. |
| michat.metrics.serviceMonitor.endpoints[0].interval | string | `"30s"` | Prometheus ServiceMonitor interval. |
| michat.metrics.serviceMonitor.endpoints[0].metricRelabelings | list | `[]` | Prometheus MetricRelabelConfigs to apply to samples before ingestion. |
| michat.metrics.serviceMonitor.endpoints[0].path | string | `"/metrics"` | Path used by the Prometheus ServiceMonitor to scrape metrics. |
| michat.metrics.serviceMonitor.endpoints[0].relabelings | list | `[]` | Prometheus RelabelConfigs to apply to samples before scraping. |
| michat.metrics.serviceMonitor.endpoints[0].scheme | string | `""` | Prometheus ServiceMonitor scheme. |
| michat.metrics.serviceMonitor.endpoints[0].scrapeTimeout | string | `"10s"` | Prometheus ServiceMonitor scrapeTimeout. If empty, Prometheus uses the global scrape timeout unless it is less than the target's scrape interval value in which the latter is used. |
| michat.metrics.serviceMonitor.endpoints[0].selector | object | `{}` | Prometheus ServiceMonitor selector. |
| michat.metrics.serviceMonitor.endpoints[0].tlsConfig | object | `{}` | Prometheus ServiceMonitor tlsConfig. |
| michat.metrics.serviceMonitor.labels | object | `{}` | Prometheus ServiceMonitor labels. |
| michat.networkPolicy.create | bool | `false` | Create NetworkPolicy object for the app. |
| michat.networkPolicy.egress | list | `[]` | Egress rules for the NetworkPolicy object. |
| michat.networkPolicy.ingress | list | `[]` | Ingress rules for the NetworkPolicy object. |
| michat.networkPolicy.policyTypes | list | `["Ingress"]` | Policy types used in the NetworkPolicy object. |
| michat.nodeSelector | object | `{}` | Default node selector for app. |
| michat.pdb.annotations | object | `{}` | Annotations to be added to app pdb. |
| michat.pdb.enabled | bool | `false` | Deploy a PodDisruptionBudget for the app |
| michat.pdb.labels | object | `{}` | Labels to be added to app pdb. |
| michat.pdb.maxUnavailable | string | `""` | Number of pods that are unavailable after eviction as number or percentage (eg.: 50%). # Has higher precedence over `server.pdb.minAvailable` |
| michat.pdb.minAvailable | string | `""` (defaults to 0 if not specified) | Number of pods that are available after eviction as number or percentage (eg.: 50%). |
| michat.podAnnotations | object | `{}` | Annotations for the app deployed pods. |
| michat.podLabels | object | `{}` | Labels for the app deployed pods. |
| michat.podSecurityContext | object | `{}` | Toggle and define pod-level security context. |
| michat.readinessProbe.enabled | bool | `true` | Whether or not enable the probe. |
| michat.readinessProbe.failureThreshold | int | `2` | Minimum consecutive failures for the probe to be considered failed after having succeeded. |
| michat.readinessProbe.initialDelaySeconds | int | `10` | Number of seconds after the container has started before probe is initiated. |
| michat.readinessProbe.periodSeconds | int | `10` | How often (in seconds) to perform the probe. |
| michat.readinessProbe.successThreshold | int | `2` | Minimum consecutive successes for the probe to be considered successful after having failed. |
| michat.readinessProbe.timeoutSeconds | int | `5` | Number of seconds after which the probe times out. |
| michat.replicaCount | int | `1` | The number of application controller pods to run. |
| michat.resources.limits.cpu | string | `"500m"` | CPU limit for the app. |
| michat.resources.limits.memory | string | `"2Gi"` | Memory limit for the app. |
| michat.resources.requests.cpu | string | `"100m"` | CPU request for the app. |
| michat.resources.requests.memory | string | `"256Mi"` | Memory request for the app. |
| michat.secrets | object | `{}` | app container env secrets, it will be injected into a secret and loaded into the container. |
| michat.service.port | int | `80` | app service port. |
| michat.service.type | string | `"ClusterIP"` | app service type. |
| michat.serviceAccount.annotations | object | `{}` | Annotations applied to created service account. |
| michat.serviceAccount.automountServiceAccountToken | bool | `false` | Should the service account access token be automount in the pod. |
| michat.serviceAccount.clusterRole.create | bool | `false` | Should the clusterRole be created. |
| michat.serviceAccount.clusterRole.rules | list | `[]` | ClusterRole rules associated with the service account. |
| michat.serviceAccount.create | bool | `false` | Create a service account. |
| michat.serviceAccount.enabled | bool | `false` | Enable the service account. |
| michat.serviceAccount.name | string | `""` | Service account name. |
| michat.serviceAccount.role.create | bool | `false` | Should the role be created. |
| michat.serviceAccount.role.rules | list | `[]` | Role rules associated with the service account. |
| michat.startupProbe.enabled | bool | `true` | Whether or not enable the probe. |
| michat.startupProbe.failureThreshold | int | `10` | Minimum consecutive failures for the probe to be considered failed after having succeeded. |
| michat.startupProbe.initialDelaySeconds | int | `0` | Number of seconds after the container has started before probe is initiated. |
| michat.startupProbe.periodSeconds | int | `10` | How often (in seconds) to perform the probe. |
| michat.startupProbe.successThreshold | int | `1` | Minimum consecutive successes for the probe to be considered successful after having failed. |
| michat.startupProbe.timeoutSeconds | int | `5` | Number of seconds after which the probe times out. |
| michat.statefulset | bool | `false` | Should the app run as a StatefulSet instead of a Deployment. |
| michat.strategy.type | string | `"RollingUpdate"` | Strategy type used to replace old Pods by new ones, can be "Recreate" or "RollingUpdate". |
| michat.tolerations | list | `[]` | Default tolerations for app. |
| michat.volumeClaims | list | `[]` | List of volumeClaims to add. |
| michat.volumeMounts | list | `[]` | List of mounts to add (normally used with `volumes` or `volumeClaims`). |
| michat.volumes | list | `[]` | List of volumes to add. |

### Other Values

| Key | Type | Default | Description |
|-----|------|---------|-------------|
| cnpg.enabled | bool | `false` | Enable Qdrant deployment. |
| fullnameOverride | string | `""` | String to fully override the default application name. |
| nameOverride | string | `""` | Provide a name in place of the default application name. |
| qdrant.enabled | bool | `false` | Enable Qdrant deployment. |

## Sources

**Source code:**

* <https://github.com/IA-Generation/bot-mattermost>

----------------------------------------------
Autogenerated from chart metadata using [helm-docs v1.14.2](https://github.com/norwoodj/helm-docs/releases/v1.14.2)
