# How To Inspect A Deployment State

## Introduction

In this guide, you will learn how to inspect the state of a deployment.

A state can be seen as a snapshot of the current inner workings of a deployment.
The following is the state transition diagram for deployments.

--8<-- "user_guides/mlops/serving/deployment-state/status-transitions.html"

States are composed of a [status](#deployment-status) and a [condition](#deployment-conditions).
While a status represents a high-level view of the state, conditions contain more detailed information closely related to infrastructure terms.

## Web UI

### Step 1: Inspect deployment status

If you have at least one deployment already created, navigate to the model deployments page by clicking on `Model Deployments` in the navigation menu on the left.

<p align="center">
  <figure>
    <img src="../../../../assets/images/guides/mlops/serving/deployments_tab_sidebar_with_list.png" alt="Deployments navigation tab">
    <figcaption>Deployments navigation tab</figcaption>
  </figure>
</p>

Once in the deployments page, find the deployment you want to inspect.
Next to the actions buttons, you can find an indicator showing the current status of the deployment.
This indicator changes its color based on the status.

To inspect the condition of the deployment, click on the name of the deployment to open the deployment overview page.

### Step 2: Inspect condition

Once in the deployment overview page, you can find the aforementioned status indicator at the top of page.
Below it, a one-line message is shown with a more detailed description of the deployment status.
This message is built using the current [condition](#deployment-conditions) of the deployment.

<p align="center">
  <figure>
    <img src="../../../../assets/images/guides/mlops/serving/deployment_condition.png" alt="Deployment status condition">
    <figcaption>Deployments status condition</figcaption>
  </figure>
</p>

### Step 3: Check nº of running instances

Additionally, you can find the nº of instances currently running by scrolling down to the `Resources per Instance` section, or by picking it in the left navigation under the deployment.

<p align="center">
  <figure>
    <img src="../../../../assets/images/guides/mlops/serving/deployment_resource_allocation.png" alt="Resource allocation for a deployment">
    <figcaption>Resource allocation for a deployment</figcaption>
  </figure>
</p>

!!! info "Scale-to-zero capabilities"
    If scale-to-zero capabilities are enabled, you can see how the nº of instances of a running deployment goes to zero and the status changes to `idle`.
    To enable scale-to-zero in a deployment, set its minimum number of instances to 0, see [Scale to zero when idle](autoscaling.md#scale-to-zero-when-idle).
    In ==Standard== mode this needs KEDA on the cluster and a predictor without a transformer; in ==Knative== mode it is always available.

## Code

### Step 1: Connect to Hopsworks

=== "Python"

  ```python
  import hopsworks


  project = hopsworks.login()

  # get Hopsworks Model Serving handle
  ms = project.get_model_serving()
  ```

### Step 2: Retrieve an existing deployment

=== "Python"

  ```python
  deployment = ms.get_deployment("mydeployment")
  ```

### Step 3: Inspect deployment state

=== "Python"

  ```python
  state = deployment.get_state()

  state.describe()
  ```

### Step 4: Check nº of running instances

=== "Python"

  ```python
  # nº of predictor instances
  deployment.resources.describe()

  # nº of transformer instances
  deployment.transformer.resources.describe()
  ```

!!! api "API reference"

    - <code class="doc-symbol doc-symbol-method"></code> [`ModelServing.get_deployment`][hsml.model_serving.ModelServing.get_deployment]
    - <code class="doc-symbol doc-symbol-class"></code> [`Deployment`][hsml.deployment.Deployment]
        - <code class="doc-symbol doc-symbol-method"></code> [`get_state`][hsml.deployment.Deployment.get_state]
    - <code class="doc-symbol doc-symbol-class"></code> [`PredictorState`][hsml.predictor_state.PredictorState]
        - <code class="doc-symbol doc-symbol-method"></code> [`describe`][hsml.predictor_state.PredictorState.describe]

    <a class="hops-api-cta" href="../../../../python-api/hopsworks/">Browse the full Python API :material-arrow-right:</a>

## Deployment status

The status of a deployment is a high-level description of its current state.

??? info "Deployment statuses"

    | Status   | Description                                                                                                                                  |
    | -------- | -------------------------------------------------------------------------------------------------------------------------------------------- |
    | CREATING | Deployment artifacts are being prepared                                                                                                      |
    | CREATED  | Deployment has never been started                                                                                                            |
    | STARTING | Deployment is starting                                                                                                                       |
    | RUNNING  | Deployment is ready and running. Predictions are served without additional latencies.                                                        |
    | IDLE     | Deployment is ready but scaled to zero or has no active replicas. Higher latencies (cold-start) are expected on the first inference request.                    |
    | FAILED   | Terminal state. The deployment has encountered an unrecoverable error. More details can be found in the status condition.                    |
    | UPDATING | Deployment is applying updates to the running instances                                                                                      |
    | STOPPING | Deployment is stopping                                                                                                                       |
    | STOPPED  | Deployment has been stopped                                                                                                                  |

## How States Are Determined

Deployment state is determined from multiple sources: the database state (whether the deployment has been deployed and its revision), KServe InferenceService conditions, pod presence (available replicas for predictor and transformer), and the artifact filesystem (whether the deployment artifact files are ready).

A revision ID and deployment version are used to distinguish between STARTING (first generation) and UPDATING (subsequent changes to a running deployment).

## Deployment conditions

A condition contains more specific information about the status of the deployment.
They are mainly useful to track the progress of starting or stopping deployments.

Status conditions contain three pieces of information: type, status and reason.
While the type describes the purpose of the condition, the status represents its progress.
Additionally, a reason field is provided with a more descriptive message of the status.

??? info "Deployment conditions"

    | Type        | Status    | Description                                                                                                                                                |
    | ----------- | --------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------- |
    | STOPPED     | `Unknown` | Deployment is stopping.                                                                                                                                    |
    |             | `True`    | Deployment is stopped. Therefore, no instances are running and no resources are allocated.                                                                 |
    | SCHEDULED   | `Unknown` | Deployment is being scheduled                                                                                                                              |
    |             | `False`   | Deployment failed to be scheduled. This is commonly due to insufficient resources to satisfy the deployment requirements                                   |
    |             | `True`    | Deployment has been scheduled successfully. At this point, resources have been already allocated for the deployment.                                       |
    | INITIALIZED | `Unknown` | Deployment is initializing. This step involves initialization tasks such as pulling docker images or mounting data volumes                                 |
    |             | `False`   | Deployment failed to initialized                                                                                                                           |
    |             | `True`    | Deployment has been initialized successfully. At this point, the docker images have been pulled and data volumes mounted                                   |
    | STARTED     | `Unknown` | Deployment is starting. In this step, the model server is started and predictor / transformer scripts (if provided) are executed                           |
    |             | `False`   | Deployment failed to start. This can be due to errors in the predictor / transformer script, missing dependencies or model server incompatibilities.       |
    |             | `True`    | Deployment has been started successfully. At this point, the model server has been started and the predictor / transformer scripts (if provided) executed. |
    | READY       | `Unknown` | Connectivity is being set up.                                                                                                                              |
    |             | `False`   | Connectivity failed to be set up, mainly due to networking issues.                                                                                         |
    |             | `True`    | Connectivity has been set up and the deployment is ready                                                                                                   |

Condition transitions while a deployment starts:

--8<-- "user_guides/mlops/serving/deployment-state/conditions-starting.html"

Condition transitions while a deployment stops:

--8<-- "user_guides/mlops/serving/deployment-state/conditions-stopping.html"
