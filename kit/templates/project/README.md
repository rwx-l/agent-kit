# {{PROJECT_NAME}}

{{ONE_SENTENCE_DESCRIPTION}}

## Installation

### Prerequisites

{{PREREQUISITES_WITH_VERSIONS}}

### Set up a local checkout

```sh
git clone {{REPOSITORY_URL}}
cd {{PROJECT_DIRECTORY}}
```

{{ENVIRONMENT_SETUP_INSTRUCTIONS}}

{{DEPENDENCY_INSTALL_COMMANDS}}

{{LOCAL_SERVICES_AND_DATABASE_SETUP_INSTRUCTIONS}}

Verify the setup with:

```sh
bash init.sh --smoke
```

This installs dependencies, starts configured local services, prepares the database,
and checks that the app answers before stopping the app. Compose services remain
running; use the shutdown instructions below when you no longer need them.

## Running

Start the local app:

```sh
bash init.sh
```

The script repeats setup safely and keeps the app running until stopped.

{{LOCAL_URL_OR_CLI_USAGE}}

{{DIRECT_RUN_COMMANDS}}

Stop the app with `Ctrl+C` in the terminal running `init.sh`. Server output is in
`.init/dev-server.log`.

{{LOCAL_SERVICES_SHUTDOWN_COMMANDS}}

<!-- Bootstrap: replace every placeholder with tested project commands. For a
library or CLI, replace the server-specific instructions with installation and
usage examples; init.sh has no persistent app process when DEV_SERVER_CMD is empty.
Remove inapplicable steps and this comment before handing over the project. -->
