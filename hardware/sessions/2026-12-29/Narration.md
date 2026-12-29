# KAAN · FAN1 demo script

## 00:00 · The owner’s question

A motor is still running through a scheduled break. What did it cost? And if someone taps Done, can the owner tell whether it actually stopped? We built KAAN to answer those questions, even when a factory is offline.

## 00:15 · The bench

This is our physical prototype, Fan One. A twelve volt fan stands in for a single motor. The blue current sensor measures the fan branch. The ESP32 sends readings to a laptop over USB. The operator controls the switch. The software only observes.

## 00:35 · USB capture

These are thirty consecutive packets from 29 December. We are replaying them at twice their original speed. The fan supply was unplugged. The small readings here are sensor indications with no external supply. This verifies the data link. Only a powered trace can show the fan running.

## 00:56 · A real switch event

Here is the 28 December powered run, starting after the fan spun up. Watch the measured watts. Across fifteen steady readings the fan drew about two point zero six watts. Now the operator switches it off. The current drops close to zero while the supply stays present. That is how we distinguish a stop from pulling the plug.

## 01:21 · The measured change

The sensor reported about one hundred and eighty one milliamps while running, and a tenth of a milliamp after the stop. The change in power was about two watts. We measured the change. To estimate energy saved, we would also need to know how long the fan would otherwise have run.

## 01:39 · A short event

During a separate start, we sampled one hundred times a second. The fan looked normal, but the voltage reading fell from eleven point seven volts to two point five six before it recovered. This is a diagnostic finding. We paused further powered runs, and gave this event no savings credit.

## 02:00 · From fan to factory

Here is the same operational question in our simulated factory. Which motor is still running during a break? An operator can open a fix card in a local language and acknowledge the work. The site gateway can serve these screens without an internet connection.

## 02:17 · The two checks

Now we switch to a software rehearsal using a constant two point one six watt load. The scheduled break lasts fifteen minutes. Three consecutive minutes of running trigger the alert. At minute four, the simulated operator acknowledges it. At minute five the simulated meter sees a stop. The gateway waits to see how long that stop lasts.

## 02:44 · The ledger

For the first five minutes, the simulated load uses zero point one eight watt hours. For the remaining ten minutes, the gateway estimates zero point three six watt hours avoided. Here is the resulting ledger entry. We replayed the readings and reproduced the result.

## 03:02 · Control cases

What happens if the operator taps Done but the load keeps running? The gateway credits zero. A stop without an acknowledgement also earns zero. And if the fan restarts after just one minute, the estimate falls to one tenth of the full amount.

## 03:18 · Factory simulation

We also tested the software on seven hundred and twenty simulated interventions. At the ninetieth percentile, the absolute error in estimated savings was just over three percent. Thirteen interventions still exceeded true savings by more than one percent. These are simulation results.

## 03:38 · What we can show

The bench shows a real change in power, and a startup event that was easy to miss. The software shows when an operator action deserves credit, and when it does not. Our next milestone is independent measurement on a stable supply, followed by a complete recorded break trial.
