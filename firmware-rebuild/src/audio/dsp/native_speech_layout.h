/* SPDX-License-Identifier: Apache-2.0
 * Speech overlay data. These structures describe the bytes copied by
 * native_audio_InstallSpeechDecoder, immediately after WeightLpc.
 * The installed state is mutable. The input image supplies coefficients
 * only at local build time. No recorded voice or compressed frame is here.
 */
#ifndef NATIVE_SPEECH_LAYOUT_H
#define NATIVE_SPEECH_LAYOUT_H
#include <stddef.h>

/* The ROM record begins two bytes before the next word boundary. Explicit
 * reserved fields keep word offsets aligned after installation at 0x2916.
 * This is a packed reset template, not a pointer to mutable C storage. */
struct __attribute__((packed,aligned(2))) SpeechInitialState {
    short reserved_2916, repeats, reserved_291a;
    short excitation_history[154], excitation_frame[40];
    short *excitation;
    short last_lsp[10], synthesis_memory[10];
    short sharpening, last_lag, bad_frame_state, reserved_2ad2;
    short gain_history[9], lag, lag_state[2], previous_lags[9], reserved_2afe;
    short energy_history[60], background_count, source_seed;
    short smoothing[10], mean_lsf[10], spectral_errors[10], past_lsf[10];
    short pitch_state[8], gain_state[8], predictor[4], dispersion_state[8];
    short elapsed, reciprocal_period, log_energy, previous_log_energy;
    unsigned noise_seed;
    short current_lsp[10], previous_lsp[10];
    short spectrum_history[8][10], spectrum_index, reserved_2cda;
    short deviations[8][10], prediction_gain, reserved_2d7e;
    short dtx_energy_history[8], energy_index, energy_offset;
    short hangover, analysis_count, sid, sid_data, sid_update, reserved_2d9e;
    int receive_state;
    short dtx_initialized, reserved_2da6;
    int last_mode;
    const unsigned char *input;
    unsigned length, position, overflow;
};

struct SpeechTables {
    const short *widths[2], *permutations[2];
    short reserved_2dcc[2], pulse_positions[16];
    short predictor_weights[4], auxiliary_weights[4], field_counts[2];
    short voiced_widths[17], pad_2e26, sid_widths[5], pad_2e32;
    short bit_counts[2], reserved_2e38[2], auxiliary_counts[2], reserved_2e40[2];
    short voiced_order[95], pad_2f02, sid_order[35], pad_2f4a;
    short initial_lsf[10], initial_lsp[10], dtx_delta[10], dtx_offset[2];
    short inverse_sqrt[49], pad_2fee, log2_values[33], pad_3032;
    short dispersion_low[40], dispersion_mid[40], exp2_values[33], pad_3116;
    short pitch_interpolation[61], pad_3192;
};

#define FIELD(type,base,n,a) _Static_assert((base)+offsetof(struct type,n)==(a),#n)
#define STATE(n,a) FIELD(SpeechInitialState,0x2916,n,a)
#define TABLE(n,a) FIELD(SpeechTables,0x2dbc,n,a)
_Static_assert(sizeof(short)==2 && sizeof(int)==4 && sizeof(const short*)==4,"C33 layout");
_Static_assert(sizeof(struct SpeechInitialState)==1190,"speech reset extent");
_Static_assert(sizeof(struct SpeechTables)==984,"speech tables extent");
STATE(repeats,0x2918); STATE(excitation_history,0x291c); STATE(excitation_frame,0x2a50);
STATE(excitation,0x2aa0); STATE(last_lsp,0x2aa4); STATE(synthesis_memory,0x2ab8);
STATE(sharpening,0x2acc); STATE(last_lag,0x2ace); STATE(bad_frame_state,0x2ad0);
STATE(gain_history,0x2ad4); STATE(lag,0x2ae6); STATE(previous_lags,0x2aec);
STATE(energy_history,0x2b00); STATE(background_count,0x2b78); STATE(source_seed,0x2b7a);
STATE(smoothing,0x2b7c); STATE(mean_lsf,0x2b90); STATE(spectral_errors,0x2ba4);
STATE(past_lsf,0x2bb8); STATE(pitch_state,0x2bcc); STATE(gain_state,0x2bdc);
STATE(predictor,0x2bec); STATE(dispersion_state,0x2bf4);
STATE(elapsed,0x2c04); STATE(noise_seed,0x2c0c); STATE(current_lsp,0x2c10);
STATE(previous_lsp,0x2c24); STATE(spectrum_history,0x2c38); STATE(spectrum_index,0x2cd8);
STATE(deviations,0x2cdc); STATE(prediction_gain,0x2d7c); STATE(dtx_energy_history,0x2d80);
STATE(energy_index,0x2d90); STATE(energy_offset,0x2d92); STATE(receive_state,0x2da0);
STATE(dtx_initialized,0x2da4); STATE(last_mode,0x2da8); STATE(input,0x2dac);
STATE(length,0x2db0); STATE(position,0x2db4); STATE(overflow,0x2db8);
TABLE(widths,0x2dbc); TABLE(permutations,0x2dc4); TABLE(pulse_positions,0x2dd0);
TABLE(predictor_weights,0x2df0); TABLE(auxiliary_weights,0x2df8); TABLE(field_counts,0x2e00);
TABLE(voiced_widths,0x2e04); TABLE(sid_widths,0x2e28); TABLE(bit_counts,0x2e34);
TABLE(auxiliary_counts,0x2e3c); TABLE(voiced_order,0x2e44); TABLE(sid_order,0x2f04);
TABLE(initial_lsf,0x2f4c); TABLE(initial_lsp,0x2f60); TABLE(dtx_delta,0x2f74);
TABLE(dtx_offset,0x2f88); TABLE(inverse_sqrt,0x2f8c); TABLE(log2_values,0x2ff0);
TABLE(dispersion_low,0x3034); TABLE(dispersion_mid,0x3084); TABLE(exp2_values,0x30d4);
TABLE(pitch_interpolation,0x3118);
#undef TABLE
#undef STATE
#undef FIELD
#endif
