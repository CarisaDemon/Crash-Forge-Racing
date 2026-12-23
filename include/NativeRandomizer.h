#ifndef NATIVE_RANDOMIZER_H
#define NATIVE_RANDOMIZER_H

/* Opt-in mode: --randomizer [--randomizer-seed=N]. Off by default. */
void NativeRandomizer_ConfigureFromArgs(int argc, char **argv);
int NativeRandomizer_IsEnabled(void);
/* Returns the level to load; randomizes human loadouts when it rolls. */
int NativeRandomizer_OnLoadRequest(int levelID);

#endif
