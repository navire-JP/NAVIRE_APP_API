import React, { forwardRef, useState } from 'react';
import { Pressable, StyleSheet, Text, TextInput, TextInputInstance, TextInputProps, View } from 'react-native';
import { colors, fonts } from '@/theme';
import { Icon } from './Icon';

export const Field = forwardRef<TextInputInstance, TextInputProps & { label: string; secure?: boolean }>(
  function Field({ label, secure, style, ...rest }, ref) {
    const [focus, setFocus] = useState(false);
    const [hidden, setHidden] = useState(true);
    return (
      <View style={{ gap: 7 }}>
        <Text style={s.label}>{label}</Text>
        <View style={[s.box, focus && { borderColor: colors.blueLine, backgroundColor: colors.panel2 }]}>
          <TextInput
            ref={ref}
            placeholderTextColor={colors.text4}
            selectionColor={colors.blue}
            secureTextEntry={secure && hidden}
            onFocus={() => setFocus(true)}
            onBlur={() => setFocus(false)}
            style={[s.input, style]}
            {...rest}
          />
          {secure && (
            <Pressable hitSlop={10} onPress={() => setHidden((h) => !h)} style={{ paddingHorizontal: 12 }}>
              <Icon name="eye" size={18} color={hidden ? colors.text4 : colors.blue} />
            </Pressable>
          )}
        </View>
      </View>
    );
  },
);

const s = StyleSheet.create({
  label: { fontFamily: fonts.medium, fontSize: 12.5, color: colors.text3 },
  box: { flexDirection: 'row', alignItems: 'center', height: 50, borderRadius: 14, backgroundColor: colors.panel, borderWidth: 1, borderColor: colors.line },
  input: { flex: 1, height: '100%', paddingHorizontal: 16, color: colors.text, fontFamily: fonts.regular, fontSize: 15 },
});
